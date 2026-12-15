
import cv2
import numpy as np
import tkinter as tk
from tkinter import messagebox
from PIL import Image, ImageTk
from datetime import datetime


class AirCanvasApp:

    def __init__(self, root):
        self.root = root
        self.root.title("AIR CANVAS | Virtual Drawing Studio")
        self.root.geometry("1450x790")
        self.root.configure(bg="#171923")
        self.root.resizable(False, False)

        # Kamera
        self.camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

        if not self.camera.isOpened():
            messagebox.showerror("Hata", "Kamera acilamadi!")
            self.root.destroy()
            return

        # Takip edilecek nesnenin HSV renk araliklari
        # Mavi: onceki uygulamadaki calisan degerler korunmustur.
        self.tracking_color = "Mavi"
        self.tracking_ranges = {
            "Mavi": [
                (np.array([90, 80, 50]), np.array([130, 255, 255]))
            ],
            "Kirmizi": [
                (np.array([0, 100, 70]), np.array([10, 255, 255])),
                (np.array([170, 100, 70]), np.array([179, 255, 255]))
            ],
            "Yesil": [
                (np.array([35, 70, 50]), np.array([85, 255, 255]))
            ],
            "Sari": [
                (np.array([20, 100, 80]), np.array([35, 255, 255]))
            ],
            "Turuncu": [
                (np.array([10, 120, 80]), np.array([20, 255, 255]))
            ],
            "Pembe": [
                (np.array([145, 60, 80]), np.array([169, 255, 255]))
            ],
            "Mor": [
                (np.array([125, 60, 50]), np.array([145, 255, 255]))
            ],
            "Turkuaz": [
                (np.array([80, 70, 60]), np.array([100, 255, 255]))
            ]
        }

        # HSV kalibrasyonu: varsayilan araliklar, kaydirici acilana kadar kullanilir.
        self.custom_hsv_range = None
        self.hsv_calibration_window = None
        self.hsv_scales = {}

        # Cizim renkleri (BGR) - takip renginden bagimsiz
        self.colors = {
            "Mavi": (255, 0, 0),
            "Kirmizi": (0, 0, 255),
            "Yesil": (0, 255, 0),
            "Sari": (0, 255, 255),
            "Mor": (255, 0, 255),
            "Turuncu": (0, 165, 255),
            "Pembe": (203, 192, 255),
            "Turkuaz": (208, 224, 64)
        }

        self.selected_color = "Mavi"
        self.eraser_mode = False

        # Firca kalinliklari
        self.brush_sizes = {
            "Ince": 3,
            "Orta": 6,
            "Kalin": 10
        }

        self.brush_size = 6

        # Cizim kontrolu
        self.drawing_enabled = False

        # EMA takip
        self.alpha = 0.35
        self.smoothed_point = None
        self.previous_point = None

        # Takip goruntusu ve hassasiyet ayarlari
        self.show_contour = True
        self.show_center = True
        self.min_tracking_area = 1000

        # Cizim katmani
        self.canvas = np.zeros(
            (480, 640, 3),
            dtype=np.uint8
        )

        # Undo / Redo gecmisi
        self.undo_stack = []
        self.redo_stack = []
        self.max_history = 20
        self.stroke_active = False

        # Morfolojik islemler
        self.kernel = np.ones(
            (5, 5),
            np.uint8
        )

        self.create_interface()

        # Klavye kisayollari
        self.register_shortcuts()

        self.root.protocol(
            "WM_DELETE_WINDOW",
            self.close_app
        )

        self.update_camera()

    # -------------------------
    # ARAYUZ
    # -------------------------

    def create_interface(self):

        header = tk.Frame(
            self.root,
            bg="#171923"
        )
        header.pack(fill="x", pady=12)

        tk.Label(
            header,
            text="AIR CANVAS",
            font=("Arial", 25, "bold"),
            fg="#65A7FF",
            bg="#171923"
        ).pack()

        tk.Label(
            header,
            text="Computer Vision Based Virtual Drawing Studio",
            font=("Arial", 10),
            fg="#A0AEC0",
            bg="#171923"
        ).pack(pady=3)

        main = tk.Frame(
            self.root,
            bg="#171923"
        )
        main.pack(padx=15, pady=10)

        # KAMERA PANELI
        camera_frame = tk.Frame(
            main,
            bg="#252B3A",
            padx=10,
            pady=10
        )

        camera_frame.grid(
            row=0,
            column=0,
            padx=7,
            sticky="n"
        )

        tk.Label(
            camera_frame,
            text="LIVE CAMERA",
            font=("Arial", 12, "bold"),
            fg="white",
            bg="#252B3A"
        ).pack(pady=8)

        self.video_label = tk.Label(
            camera_frame,
            bg="black",
            width=480,
            height=360
        )

        self.video_label.pack()

        # AYRI CIZIM TUVALI
        canvas_frame = tk.Frame(
            main,
            bg="#252B3A",
            padx=10,
            pady=10
        )

        canvas_frame.grid(
            row=0,
            column=1,
            padx=7,
            sticky="n"
        )

        tk.Label(
            canvas_frame,
            text="DRAWING CANVAS",
            font=("Arial", 12, "bold"),
            fg="white",
            bg="#252B3A"
        ).pack(pady=8)

        self.canvas_label = tk.Label(
            canvas_frame,
            bg="white",
            width=480,
            height=360
        )

        self.canvas_label.pack()

        # KONTROL PANELI
        panel = tk.Frame(
            main,
            bg="#252B3A",
            width=240,
            height=560,
            padx=12,
            pady=10
        )

        panel.grid(
            row=0,
            column=2,
            padx=7,
            sticky="n"
        )

        panel.grid_propagate(False)

        tk.Label(
            panel,
            text="CONTROL PANEL",
            font=("Arial", 14, "bold"),
            fg="white",
            bg="#252B3A"
        ).pack(pady=7)

        # Renk secimi
        tk.Label(
            panel,
            text="Drawing Color",
            fg="#A0AEC0",
            bg="#252B3A",
            font=("Arial", 10)
        ).pack(pady=3)

        color_options = [
            ("Mavi", "#3182CE"),
            ("Kirmizi", "#E53E3E"),
            ("Yesil", "#38A169"),
            ("Sari", "#D69E2E"),
            ("Mor", "#805AD5"),
            ("Turuncu", "#DD6B20"),
            ("Pembe", "#D53F8C"),
            ("Turkuaz", "#319795")
        ]

        # Sekiz cizim rengini iki satir halinde goster
        color_frame = tk.Frame(panel, bg="#252B3A")
        color_frame.pack()

        for index, (name, color) in enumerate(color_options):
            button_row = index // 4
            button_column = index % 4

            tk.Button(
                color_frame,
                text=name,
                bg=color,
                fg="white",
                activebackground=color,
                font=("Arial", 8, "bold"),
                width=7,
                relief="flat",
                command=lambda n=name: self.select_color(n)
            ).grid(
                row=button_row,
                column=button_column,
                padx=2,
                pady=2,
                sticky="ew"
            )

        # Takip nesnesi rengi (cizim renginden bagimsiz)
        tk.Label(
            panel,
            text="Tracking Object Color",
            fg="#A0AEC0",
            bg="#252B3A",
            font=("Arial", 9)
        ).pack(pady=(7, 2))

        tracking_frame = tk.Frame(panel, bg="#252B3A")
        tracking_frame.pack()

        tracking_button_colors = [
            ("Mavi", "#3182CE"),
            ("Kirmizi", "#E53E3E"),
            ("Yesil", "#38A169"),
            ("Sari", "#D69E2E"),
            ("Mor", "#805AD5"),
            ("Turuncu", "#DD6B20"),
            ("Pembe", "#D53F8C"),
            ("Turkuaz", "#319795")
        ]

        for index, (name, color) in enumerate(tracking_button_colors):
            button_row = index // 4
            button_column = index % 4

            # Iki satir halinde sekiz takip rengi
            if button_row == 0:
                target_frame = tracking_frame
            else:
                if not hasattr(self, "tracking_frame_second"):
                    self.tracking_frame_second = tk.Frame(
                        panel,
                        bg="#252B3A"
                    )
                    self.tracking_frame_second.pack()

                target_frame = self.tracking_frame_second

            tk.Button(
                target_frame,
                text=name,
                bg=color,
                fg="white",
                activebackground=color,
                font=("Arial", 7, "bold"),
                width=7,
                relief="flat",
                command=lambda n=name: self.select_tracking_color(n)
            ).pack(side="left", padx=1, pady=2)

        self.tracking_color_label = tk.Label(
            panel,
            text="Tracking Color: Mavi",
            fg="#90CDF4",
            bg="#252B3A",
            font=("Arial", 8)
        )
        self.tracking_color_label.pack(pady=1)

        # Firca
        tk.Label(
            panel,
            text="Brush Thickness",
            fg="#A0AEC0",
            bg="#252B3A",
            font=("Arial", 10)
        ).pack(pady=(8, 3))

        brush_frame = tk.Frame(
            panel,
            bg="#252B3A"
        )
        brush_frame.pack()

        for name in self.brush_sizes:

            tk.Button(
                brush_frame,
                text=name,
                bg="#4A5568",
                fg="white",
                font=("Arial", 8, "bold"),
                width=6,
                relief="flat",
                command=lambda n=name: self.select_brush(n)
            ).pack(side="left", padx=2)

        self.brush_label = tk.Label(
            panel,
            text="Brush: Orta (6)",
            fg="#90CDF4",
            bg="#252B3A",
            font=("Arial", 9)
        )
        self.brush_label.pack(pady=3)

        # TAKIP AYARLARI
        tk.Label(
            panel,
            text="Tracking Settings",
            fg="#A0AEC0",
            bg="#252B3A",
            font=("Arial", 10, "bold")
        ).pack(pady=(7, 2))

        tk.Button(
            panel,
            text="HSV CALIBRATION",
            bg="#4A5568",
            fg="white",
            font=("Arial", 8, "bold"),
            width=17,
            relief="flat",
            command=self.open_hsv_calibration
        ).pack(pady=(3, 4))

        self.contour_var = tk.BooleanVar(value=True)
        tk.Checkbutton(
            panel,
            text="Show Contour",
            variable=self.contour_var,
            command=self.toggle_contour_display,
            fg="white",
            bg="#252B3A",
            activebackground="#252B3A",
            activeforeground="white",
            selectcolor="#4A5568",
            font=("Arial", 8)
        ).pack(anchor="w", padx=8)

        self.center_var = tk.BooleanVar(value=True)
        tk.Checkbutton(
            panel,
            text="Show Center Point",
            variable=self.center_var,
            command=self.toggle_center_display,
            fg="white",
            bg="#252B3A",
            activebackground="#252B3A",
            activeforeground="white",
            selectcolor="#4A5568",
            font=("Arial", 8)
        ).pack(anchor="w", padx=8)

        tk.Label(
            panel,
            text="Tracking Sensitivity",
            fg="#A0AEC0",
            bg="#252B3A",
            font=("Arial", 8)
        ).pack(pady=(4, 0))

        self.sensitivity_value = tk.Label(
            panel,
            text="1000",
            fg="#90CDF4",
            bg="#252B3A",
            font=("Arial", 8)
        )
        self.sensitivity_value.pack()

        self.sensitivity_scale = tk.Scale(
            panel,
            from_=300,
            to=2500,
            orient="horizontal",
            resolution=100,
            length=180,
            showvalue=False,
            command=self.change_tracking_sensitivity,
            bg="#252B3A",
            fg="white",
            troughcolor="#4A5568",
            highlightthickness=0,
            bd=0
        )
        self.sensitivity_scale.set(1000)
        self.sensitivity_scale.pack()

        # START / STOP
        self.draw_button = tk.Button(
            panel,
            text="START DRAWING",
            bg="#2F855A",
            fg="white",
            font=("Arial", 10, "bold"),
            width=17,
            relief="flat",
            command=self.toggle_drawing
        )
        self.draw_button.pack(pady=(7, 3))

        # Silgi
        tk.Button(
            panel,
            text="ERASER",
            bg="#718096",
            fg="white",
            font=("Arial", 10, "bold"),
            width=17,
            relief="flat",
            command=self.activate_eraser
        ).pack(pady=3)

        # Undo / Redo
        history_frame = tk.Frame(
            panel,
            bg="#252B3A"
        )
        history_frame.pack(pady=4)

        tk.Button(
            history_frame,
            text="UNDO",
            bg="#4A5568",
            fg="white",
            width=7,
            relief="flat",
            command=self.undo
        ).pack(side="left", padx=3)

        tk.Button(
            history_frame,
            text="REDO",
            bg="#4A5568",
            fg="white",
            width=7,
            relief="flat",
            command=self.redo
        ).pack(side="left", padx=3)

        # Temizle
        tk.Button(
            panel,
            text="CLEAR CANVAS",
            bg="#C05621",
            fg="white",
            font=("Arial", 10, "bold"),
            width=17,
            relief="flat",
            command=self.clear_canvas
        ).pack(pady=3)

        # Kaydet
        tk.Button(
            panel,
            text="SAVE PNG",
            bg="#2F855A",
            fg="white",
            font=("Arial", 10, "bold"),
            width=17,
            relief="flat",
            command=self.save_canvas
        ).pack(pady=3)

        # Durum
        self.status_label = tk.Label(
            panel,
            text="Selected: Mavi",
            fg="#90CDF4",
            bg="#252B3A",
            font=("Arial", 9, "bold")
        )
        self.status_label.pack(pady=(7, 2))

        self.tracking_label = tk.Label(
            panel,
            text="Tracking: Waiting",
            fg="#A0AEC0",
            bg="#252B3A",
            font=("Arial", 9)
        )
        self.tracking_label.pack(pady=2)

        self.drawing_label = tk.Label(
            panel,
            text="Drawing: OFF",
            fg="#FC8181",
            bg="#252B3A",
            font=("Arial", 9, "bold")
        )
        self.drawing_label.pack(pady=2)

    # -------------------------
    # KLAVYE KISAYOLLARI
    # -------------------------

    def register_shortcuts(self):
        # Ctrl+Z: Geri al
        self.root.bind_all(
            "<Control-z>",
            lambda event: (self.undo(), "break")[1]
        )
        self.root.bind_all(
            "<Control-Z>",
            lambda event: (self.undo(), "break")[1]
        )

        # Ctrl+Y: Yinele
        self.root.bind_all(
            "<Control-y>",
            lambda event: (self.redo(), "break")[1]
        )
        self.root.bind_all(
            "<Control-Y>",
            lambda event: (self.redo(), "break")[1]
        )

        # C: Tuvali temizle
        self.root.bind_all(
            "<KeyPress-c>",
            lambda event: (self.clear_canvas(), "break")[1]
        )
        self.root.bind_all(
            "<KeyPress-C>",
            lambda event: (self.clear_canvas(), "break")[1]
        )

        # S: PNG olarak kaydet
        self.root.bind_all(
            "<KeyPress-s>",
            lambda event: (self.save_canvas(), "break")[1]
        )
        self.root.bind_all(
            "<KeyPress-S>",
            lambda event: (self.save_canvas(), "break")[1]
        )

    # -------------------------
    # HSV RENK KALIBRASYONU
    # -------------------------

    def open_hsv_calibration(self):
        if self.hsv_calibration_window is not None:
            if self.hsv_calibration_window.winfo_exists():
                self.hsv_calibration_window.lift()
                return

        window = tk.Toplevel(self.root)
        self.hsv_calibration_window = window
        window.title("HSV Color Calibration")
        window.geometry("390x440")
        window.resizable(False, False)
        window.configure(bg="#252B3A")

        tk.Label(
            window,
            text=f"HSV Calibration - {self.tracking_color}",
            font=("Arial", 14, "bold"),
            fg="white",
            bg="#252B3A"
        ).pack(pady=(14, 5))

        tk.Label(
            window,
            text="Kaydiricilari degistirerek takip edilecek renk araligini ayarlayin.",
            font=("Arial", 9),
            fg="#A0AEC0",
            bg="#252B3A",
            wraplength=340
        ).pack(pady=(0, 10))

        lower, upper = self.tracking_ranges[self.tracking_color][0]
        initial_values = {
            "H Min": int(lower[0]), "H Max": int(upper[0]),
            "S Min": int(lower[1]), "S Max": int(upper[1]),
            "V Min": int(lower[2]), "V Max": int(upper[2])
        }

        self.hsv_scales = {}
        for name, maximum in (
            ("H Min", 179), ("H Max", 179),
            ("S Min", 255), ("S Max", 255),
            ("V Min", 255), ("V Max", 255)
        ):
            row = tk.Frame(window, bg="#252B3A")
            row.pack(fill="x", padx=22, pady=3)

            tk.Label(
                row, text=name, width=7, anchor="w",
                fg="white", bg="#252B3A", font=("Arial", 9)
            ).pack(side="left")

            value_label = tk.Label(
                row, text=str(initial_values[name]), width=4,
                fg="#90CDF4", bg="#252B3A", font=("Arial", 9, "bold")
            )
            value_label.pack(side="right")

            scale = tk.Scale(
                row, from_=0, to=maximum, orient="horizontal",
                resolution=1, length=220, showvalue=False,
                bg="#252B3A", fg="white", troughcolor="#4A5568",
                highlightthickness=0, bd=0
            )
            scale.set(initial_values[name])
            scale.configure(
                command=lambda value, key=name, label=value_label:
                    self.update_hsv_calibration(key, value, label)
            )
            scale.pack(side="left", padx=5)
            self.hsv_scales[name] = scale

        buttons = tk.Frame(window, bg="#252B3A")
        buttons.pack(pady=14)

        tk.Button(
            buttons, text="RESET", bg="#718096", fg="white",
            width=10, relief="flat", command=self.reset_hsv_calibration
        ).pack(side="left", padx=5)

        tk.Button(
            buttons, text="CLOSE", bg="#2F855A", fg="white",
            width=10, relief="flat", command=window.destroy
        ).pack(side="left", padx=5)

        window.protocol("WM_DELETE_WINDOW", window.destroy)

    def update_hsv_calibration(self, changed_name, value, value_label):
        value_label.config(text=str(int(float(value))))
        if not self.hsv_scales:
            return

        values = {name: int(scale.get()) for name, scale in self.hsv_scales.items()}
        for minimum, maximum in (
            ("H Min", "H Max"), ("S Min", "S Max"), ("V Min", "V Max")
        ):
            if values[minimum] > values[maximum]:
                if changed_name == minimum:
                    self.hsv_scales[maximum].set(values[minimum])
                else:
                    self.hsv_scales[minimum].set(values[maximum])
                return

        lower = np.array(
            [values["H Min"], values["S Min"], values["V Min"]],
            dtype=np.uint8
        )
        upper = np.array(
            [values["H Max"], values["S Max"], values["V Max"]],
            dtype=np.uint8
        )
        self.custom_hsv_range = (lower, upper)
        self.reset_stroke()

    def reset_hsv_calibration(self):
        self.custom_hsv_range = None
        if self.hsv_calibration_window is not None:
            if self.hsv_calibration_window.winfo_exists():
                self.hsv_calibration_window.destroy()
        self.hsv_calibration_window = None
        self.hsv_scales = {}
        self.open_hsv_calibration()

    # -------------------------
    # TAKIP GORUNTUSU AYARLARI
    # -------------------------

    def toggle_contour_display(self):
        self.show_contour = self.contour_var.get()

    def toggle_center_display(self):
        self.show_center = self.center_var.get()

    def change_tracking_sensitivity(self, value):
        self.min_tracking_area = int(float(value))
        self.sensitivity_value.config(
            text=str(self.min_tracking_area)
        )
        self.reset_stroke()

    # -------------------------
    # RENK VE FIRCA
    # -------------------------

    def select_color(self, color):

        self.selected_color = color
        self.eraser_mode = False
        self.reset_stroke()

        self.status_label.config(
            text=f"Selected: {color}"
        )

    def select_tracking_color(self, color):

        self.tracking_color = color
        self.custom_hsv_range = None
        self.reset_stroke()
        self.smoothed_point = None

        if hasattr(self, "point_history"):
            self.point_history.clear()

        self.tracking_color_label.config(
            text=f"Tracking Color: {color}"
        )

        self.tracking_label.config(
            text="Tracking: Waiting",
            fg="#A0AEC0"
        )

    def select_brush(self, brush):

        self.brush_size = self.brush_sizes[brush]
        self.reset_stroke()

        self.brush_label.config(
            text=f"Brush: {brush} ({self.brush_size})"
        )

    # -------------------------
    # CIZIM KONTROLU
    # -------------------------

    def toggle_drawing(self):

        self.drawing_enabled = not self.drawing_enabled
        self.reset_stroke()

        if self.drawing_enabled:

            self.draw_button.config(
                text="STOP DRAWING",
                bg="#C53030"
            )

            self.drawing_label.config(
                text="Drawing: ON",
                fg="#68D391"
            )

        else:

            self.draw_button.config(
                text="START DRAWING",
                bg="#2F855A"
            )

            self.drawing_label.config(
                text="Drawing: OFF",
                fg="#FC8181"
            )

    def activate_eraser(self):

        self.eraser_mode = True
        self.reset_stroke()

        self.status_label.config(
            text="Eraser Mode Active"
        )

    def reset_stroke(self):

        self.previous_point = None
        self.stroke_active = False

    # -------------------------
    # UNDO / REDO
    # -------------------------

    def save_history(self):

        self.undo_stack.append(
            self.canvas.copy()
        )

        if len(self.undo_stack) > self.max_history:
            self.undo_stack.pop(0)

        self.redo_stack.clear()

    def undo(self):

        if not self.undo_stack:
            self.status_label.config(
                text="Nothing to undo"
            )
            return

        self.redo_stack.append(
            self.canvas.copy()
        )

        self.canvas = self.undo_stack.pop()

        self.reset_stroke()

        self.status_label.config(
            text="Undo completed"
        )

    def redo(self):

        if not self.redo_stack:
            self.status_label.config(
                text="Nothing to redo"
            )
            return

        self.undo_stack.append(
            self.canvas.copy()
        )

        self.canvas = self.redo_stack.pop()

        self.reset_stroke()

        self.status_label.config(
            text="Redo completed"
        )

    # -------------------------
    # TUVAL TEMIZLEME
    # -------------------------

    def clear_canvas(self):

        if np.any(self.canvas):

            self.save_history()

            self.canvas = np.zeros_like(
                self.canvas
            )

        self.reset_stroke()

        self.status_label.config(
            text="Canvas Cleared"
        )

    # -------------------------
    # SEFFAF PNG KAYDETME
    # -------------------------

    def save_canvas(self):

        # Canvas'taki renk yogunlugundan alpha maskesi
        alpha = np.max(
            self.canvas,
            axis=2
        )

        # Saydam piksellerin bolunmesini onle
        valid = alpha > 0

        rgba = np.zeros(
            (480, 640, 4),
            dtype=np.uint8
        )

        # Renkleri alpha degerine gore geri olcekle
        colors = self.canvas.astype(
            np.float32
        )

        alpha_float = alpha.astype(
            np.float32
        ) / 255.0

        for channel in range(3):

            restored = np.zeros(
                (480, 640),
                dtype=np.float32
            )

            restored[valid] = (
                colors[:, :, channel][valid]
                / alpha_float[valid]
            )

            rgba[:, :, channel] = np.clip(
                restored,
                0,
                255
            ).astype(np.uint8)

        rgba[:, :, 3] = alpha

        filename = (
            "air_canvas_"
            + datetime.now().strftime("%Y%m%d_%H%M%S")
            + ".png"
        )

        success = cv2.imwrite(
            filename,
            rgba
        )

        if success:

            self.status_label.config(
                text="Transparent PNG Saved!"
            )

            messagebox.showinfo(
                "Saved",
                f"Transparent drawing saved:\n{filename}"
            )

        else:

            messagebox.showerror(
                "Error",
                "Drawing could not be saved."
            )

    # -------------------------
    # EMA TAKIP
    # -------------------------

    def smooth_coordinates(self, point):

        if self.smoothed_point is None:

            self.smoothed_point = (
                float(point[0]),
                float(point[1])
            )

        else:

            old_x, old_y = self.smoothed_point
            new_x, new_y = point

            smooth_x = (
                self.alpha * new_x
                + (1 - self.alpha) * old_x
            )

            smooth_y = (
                self.alpha * new_y
                + (1 - self.alpha) * old_y
            )

            self.smoothed_point = (
                smooth_x,
                smooth_y
            )

        return (
            int(self.smoothed_point[0]),
            int(self.smoothed_point[1])
        )

    # -------------------------
    # KAMERA VE GORUNTU ISLEME
    # -------------------------

    def update_camera(self):

        ret, frame = self.camera.read()

        if not ret:

            self.root.after(
                30,
                self.update_camera
            )
            return

        frame = cv2.flip(frame, 1)

        # HSV donusumu
        hsv = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2HSV
        )

        # Secilen takip rengine gore maske olustur
        if self.custom_hsv_range is not None:
            ranges = [self.custom_hsv_range]
        else:
            ranges = self.tracking_ranges[self.tracking_color]

        mask = np.zeros(hsv.shape[:2], dtype=np.uint8)

        for lower, upper in ranges:
            color_mask = cv2.inRange(hsv, lower, upper)
            mask = cv2.bitwise_or(mask, color_mask)

        # Morfolojik islemler
        mask = cv2.morphologyEx(
            mask,
            cv2.MORPH_OPEN,
            self.kernel
        )

        mask = cv2.morphologyEx(
            mask,
            cv2.MORPH_CLOSE,
            self.kernel
        )

        # Kontur tespiti
        contours, _ = cv2.findContours(
            mask,
            cv2.RETR_EXTERNAL,
            cv2.CHAIN_APPROX_SIMPLE
        )

        detected = False

        if contours:

            largest = max(
                contours,
                key=cv2.contourArea
            )

            area = cv2.contourArea(
                largest
            )

            if area > self.min_tracking_area:

                M = cv2.moments(
                    largest
                )

                if M["m00"] != 0:

                    cx = int(
                        M["m10"] / M["m00"]
                    )

                    cy = int(
                        M["m01"] / M["m00"]
                    )

                    point = self.smooth_coordinates(
                        (cx, cy)
                    )

                    detected = True

                    # Kontur ve merkez gostergeleri bagimsiz acilip kapatilabilir.
                    if self.show_contour:
                        cv2.drawContours(
                            frame,
                            [largest],
                            -1,
                            (0, 255, 0),
                            2
                        )

                    if self.show_center:
                        cv2.circle(
                            frame,
                            point,
                            7,
                            (0, 0, 255),
                            -1
                        )

                        cv2.putText(
                            frame,
                            f"Center: {point}",
                            (point[0] + 12, point[1] - 12),
                            cv2.FONT_HERSHEY_SIMPLEX,
                            0.5,
                            (0, 255, 0),
                            2
                        )

                    # Cizim aciksa bagimsiz tuvale ciz
                    if self.drawing_enabled:

                        if not self.stroke_active:

                            self.save_history()
                            self.stroke_active = True

                        if self.previous_point is not None:

                            if self.eraser_mode:

                                color = (0, 0, 0)
                                thickness = 35

                            else:

                                color = self.colors[
                                    self.selected_color
                                ]

                                thickness = self.brush_size

                            cv2.line(
                                self.canvas,
                                self.previous_point,
                                point,
                                color,
                                thickness,
                                cv2.LINE_AA
                            )

                        self.previous_point = point

                    else:

                        self.reset_stroke()

        if detected:

            self.tracking_label.config(
                text="Tracking: Active",
                fg="#68D391"
            )

        else:

            self.smoothed_point = None
            self.reset_stroke()

            self.tracking_label.config(
                text="Tracking: Waiting",
                fg="#A0AEC0"
            )

        # Cizim katmanini kamera goruntusune de yansit.
        # Canvas siyah arka planli oldugu icin yalnizca cizim bulunan
        # pikseller kameranin uzerine aktarilir.
        drawing_mask = np.any(self.canvas > 0, axis=2)
        frame[drawing_mask] = self.canvas[drawing_mask]

        # Kamera goruntusunu boyutlandir
        camera_display = cv2.resize(
            frame,
            (480, 360)
        )

        # Ayri tuvali beyaz zemin uzerinde goster
        alpha = (
            np.max(
                self.canvas,
                axis=2
            ).astype(np.float32) / 255.0
        )

        white_background = np.full_like(
            self.canvas,
            255,
            dtype=np.uint8
        )

        canvas_display = (
            self.canvas.astype(np.float32)
            + white_background.astype(np.float32)
            * (1 - alpha[:, :, None])
        )

        canvas_display = np.clip(
            canvas_display,
            0,
            255
        ).astype(np.uint8)

        canvas_display = cv2.resize(
            canvas_display,
            (480, 360)
        )

        # BGR -> RGB
        camera_rgb = cv2.cvtColor(
            camera_display,
            cv2.COLOR_BGR2RGB
        )

        canvas_rgb = cv2.cvtColor(
            canvas_display,
            cv2.COLOR_BGR2RGB
        )

        # Tkinter goruntuleri
        camera_image = Image.fromarray(
            camera_rgb
        )

        canvas_image = Image.fromarray(
            canvas_rgb
        )

        camera_photo = ImageTk.PhotoImage(
            image=camera_image
        )

        canvas_photo = ImageTk.PhotoImage(
            image=canvas_image
        )

        self.video_label.configure(
            image=camera_photo
        )

        self.video_label.image = camera_photo

        self.canvas_label.configure(
            image=canvas_photo
        )

        self.canvas_label.image = canvas_photo

        self.root.after(
            15,
            self.update_camera
        )

    # -------------------------
    # UYGULAMA KAPATMA
    # -------------------------

    def close_app(self):

        if self.camera.isOpened():
            self.camera.release()

        self.root.destroy()


if __name__ == "__main__":

    root = tk.Tk()

    app = AirCanvasApp(root)

    root.mainloop()
