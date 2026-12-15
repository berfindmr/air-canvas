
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
        # Modern, kamera odakli koyu tema. Goruntu isleme mantigi degistirilmemistir.
        self.theme = {
            "bg": "#0B1120",
            "surface": "#111B2E",
            "panel": "#162238",
            "panel_alt": "#1C2B43",
            "border": "#263852",
            "text": "#F1F5F9",
            "muted": "#94A3B8",
            "accent": "#60A5FA",
            "accent_hover": "#3B82F6",
            "green": "#22C55E",
            "red": "#EF4444",
            "orange": "#F97316",
            "white": "#FFFFFF",
        }
        t = self.theme
        self.root.configure(bg=t["bg"])
        self.root.geometry("1500x900")
        self.root.minsize(1400, 800)
        self.root.resizable(False, False)

        # Genel yerlesim
        outer = tk.Frame(self.root, bg=t["bg"])
        outer.pack(fill="both", expand=True, padx=24, pady=18)

        # Ust baslik alani
        header = tk.Frame(outer, bg=t["bg"])
        header.pack(fill="x", pady=(0, 18))

        brand = tk.Frame(header, bg=t["bg"])
        brand.pack(side="left", anchor="w")

        logo = tk.Label(
            brand, text="✦", font=("Arial", 25, "bold"),
            fg=t["accent"], bg=t["bg"]
        )
        logo.pack(side="left", padx=(0, 10))

        title_area = tk.Frame(brand, bg=t["bg"])
        title_area.pack(side="left")

        tk.Label(
            title_area, text="AIR CANVAS",
            font=("Arial", 23, "bold"), fg=t["text"], bg=t["bg"]
        ).pack(anchor="w")

        tk.Label(
            title_area, text="REAL-TIME COLOR TRACKING  •  VIRTUAL DRAWING STUDIO",
            font=("Arial", 8, "bold"), fg=t["muted"], bg=t["bg"]
        ).pack(anchor="w", pady=(2, 0))

        header_right = tk.Frame(header, bg=t["bg"])
        header_right.pack(side="right", anchor="e", pady=7)

        tk.Label(
            header_right, text="●  CAMERA MODE",
            font=("Arial", 9, "bold"), fg="#86EFAC",
            bg=t["surface"], padx=14, pady=9
        ).pack(side="right")

        # Ana 3 kolon: kamera, tuval, kontroller
        main = tk.Frame(outer, bg=t["bg"])
        main.pack(fill="both", expand=True)

        main.grid_columnconfigure(0, weight=1, minsize=485)
        main.grid_columnconfigure(1, weight=1, minsize=485)
        main.grid_columnconfigure(2, weight=0, minsize=286)
        main.grid_rowconfigure(0, weight=1)

        def make_card(parent, title, subtitle, column):
            card = tk.Frame(
                parent, bg=t["surface"], highlightthickness=1,
                highlightbackground=t["border"], bd=0
            )
            card.grid(row=0, column=column, padx=(0 if column == 0 else 12, 0),
                      sticky="nsew")
            top = tk.Frame(card, bg=t["surface"])
            top.pack(fill="x", padx=16, pady=(14, 10))
            tk.Label(
                top, text=title, font=("Arial", 11, "bold"),
                fg=t["text"], bg=t["surface"]
            ).pack(anchor="w")
            tk.Label(
                top, text=subtitle, font=("Arial", 8),
                fg=t["muted"], bg=t["surface"]
            ).pack(anchor="w", pady=(3, 0))
            return card

        # Kamera karti
        camera_card = make_card(
            main, "LIVE CAMERA", "Your movement, captured in real time", 0
        )
        camera_stage = tk.Frame(
            camera_card, bg="#050A13", highlightthickness=1,
            highlightbackground=t["border"], width=480, height=360
        )
        camera_stage.pack(padx=14, pady=(0, 12))
        camera_stage.pack_propagate(False)
        self.video_label = tk.Label(camera_stage, bg="#050A13", bd=0)
        self.video_label.pack(fill="both", expand=True)

        camera_footer = tk.Frame(camera_card, bg=t["surface"])
        camera_footer.pack(fill="x", padx=16, pady=(0, 14))
        tk.Label(
            camera_footer, text="● LIVE FEED", font=("Arial", 8, "bold"),
            fg="#86EFAC", bg=t["surface"]
        ).pack(side="left")
        tk.Label(
            camera_footer, text="640 × 480", font=("Arial", 8),
            fg=t["muted"], bg=t["surface"]
        ).pack(side="right")

        # Cizim tuvali karti
        canvas_card = make_card(
            main, "DRAWING CANVAS", "Your artwork appears here as you draw", 1
        )
        canvas_stage = tk.Frame(
            canvas_card, bg="#FFFFFF", highlightthickness=1,
            highlightbackground=t["border"], width=480, height=360
        )
        canvas_stage.pack(padx=14, pady=(0, 12))
        canvas_stage.pack_propagate(False)
        self.canvas_label = tk.Label(canvas_stage, bg="#FFFFFF", bd=0)
        self.canvas_label.pack(fill="both", expand=True)

        canvas_footer = tk.Frame(canvas_card, bg=t["surface"])
        canvas_footer.pack(fill="x", padx=16, pady=(0, 14))
        tk.Label(
            canvas_footer, text="● ARTBOARD", font=("Arial", 8, "bold"),
            fg=t["accent"], bg=t["surface"]
        ).pack(side="left")
        tk.Label(
            canvas_footer, text="PNG EXPORT READY", font=("Arial", 8),
            fg=t["muted"], bg=t["surface"]
        ).pack(side="right")

        # Sag kontrol paneli
        panel = tk.Frame(
            main, bg=t["panel"], width=286, height=740,
            highlightthickness=1, highlightbackground=t["border"]
        )
        panel.grid(row=0, column=2, padx=(12, 0), sticky="nsew")
        panel.grid_propagate(False)

        panel_header = tk.Frame(panel, bg=t["panel"])
        panel_header.pack(fill="x", padx=15, pady=(11, 5))
        tk.Label(
            panel_header, text="STUDIO CONTROLS",
            font=("Arial", 12, "bold"), fg=t["text"], bg=t["panel"]
        ).pack(anchor="w")
        tk.Label(
            panel_header, text="Customize your drawing experience",
            font=("Arial", 8), fg=t["muted"], bg=t["panel"]
        ).pack(anchor="w", pady=(3, 0))

        def section_label(text):
            tk.Label(
                panel, text=text.upper(), font=("Arial", 8, "bold"),
                fg=t["muted"], bg=t["panel"]
            ).pack(anchor="w", padx=15, pady=(6, 3))

        def styled_button(parent, text, command, bg=None, fg=None,
                          width=9, font_size=8):
            color = bg or t["panel_alt"]
            return tk.Button(
                parent, text=text, command=command,
                bg=color, fg=fg or t["text"],
                activebackground=t["accent_hover"],
                activeforeground=t["white"],
                font=("Arial", font_size, "bold"),
                width=width, relief="flat", bd=0,
                cursor="hand2", padx=5, pady=4,
                highlightthickness=0
            )

        # Cizim renkleri
        section_label("Drawing color")
        color_options = [
            ("Mavi", "#3182CE"), ("Kirmizi", "#E53E3E"),
            ("Yesil", "#38A169"), ("Sari", "#D69E2E"),
            ("Mor", "#805AD5"), ("Turuncu", "#DD6B20"),
            ("Pembe", "#D53F8C"), ("Turkuaz", "#319795")
        ]
        color_frame = tk.Frame(panel, bg=t["panel"])
        color_frame.pack(padx=12)
        for index, (name, color) in enumerate(color_options):
            styled_button(
                color_frame, name, lambda n=name: self.select_color(n),
                bg=color, width=7, font_size=7
            ).grid(row=index // 4, column=index % 4, padx=2, pady=2, sticky="ew")

        # Takip rengi
        section_label("Tracking object")
        tracking_frame = tk.Frame(panel, bg=t["panel"])
        tracking_frame.pack(padx=12)
        for index, (name, color) in enumerate(color_options):
            styled_button(
                tracking_frame, name,
                lambda n=name: self.select_tracking_color(n),
                bg=color, width=7, font_size=7
            ).grid(row=index // 4, column=index % 4, padx=2, pady=2, sticky="ew")

        self.tracking_color_label = tk.Label(
            panel, text="Tracking Color: Mavi",
            fg="#93C5FD", bg=t["panel"], font=("Arial", 8, "bold")
        )
        self.tracking_color_label.pack(pady=(2, 0))

        # Firca ayarlari
        section_label("Brush size")
        brush_frame = tk.Frame(panel, bg=t["panel"])
        brush_frame.pack()
        for name in self.brush_sizes:
            styled_button(
                brush_frame, name, lambda n=name: self.select_brush(n),
                width=7, font_size=7
            ).pack(side="left", padx=2)

        self.brush_label = tk.Label(
            panel, text="Brush: Orta (6)",
            fg="#93C5FD", bg=t["panel"], font=("Arial", 8)
        )
        self.brush_label.pack(pady=(2, 0))

        # Takip ayarlari
        section_label("Tracking settings")
        styled_button(
            panel, "HSV CALIBRATION", self.open_hsv_calibration,
            bg="#334B70", width=22, font_size=8
        ).pack(pady=(0, 3))

        self.contour_var = tk.BooleanVar(value=True)
        tk.Checkbutton(
            panel, text="Show Contour", variable=self.contour_var,
            command=self.toggle_contour_display, fg=t["text"],
            bg=t["panel"], activebackground=t["panel"],
            activeforeground=t["text"], selectcolor=t["panel_alt"],
            font=("Arial", 8), bd=0, highlightthickness=0
        ).pack(anchor="w", padx=18)

        self.center_var = tk.BooleanVar(value=True)
        tk.Checkbutton(
            panel, text="Show Center Point", variable=self.center_var,
            command=self.toggle_center_display, fg=t["text"],
            bg=t["panel"], activebackground=t["panel"],
            activeforeground=t["text"], selectcolor=t["panel_alt"],
            font=("Arial", 8), bd=0, highlightthickness=0
        ).pack(anchor="w", padx=18)

        tk.Label(
            panel, text="Tracking sensitivity",
            fg=t["muted"], bg=t["panel"], font=("Arial", 8)
        ).pack(pady=(5, 0))

        self.sensitivity_value = tk.Label(
            panel, text="1000", fg="#93C5FD",
            bg=t["panel"], font=("Arial", 8, "bold")
        )
        self.sensitivity_value.pack()

        self.sensitivity_scale = tk.Scale(
            panel, from_=300, to=2500, orient="horizontal",
            resolution=100, length=220, showvalue=False,
            command=self.change_tracking_sensitivity,
            bg=t["panel"], fg=t["text"], troughcolor=t["panel_alt"],
            activebackground=t["accent"], highlightthickness=0,
            bd=0, sliderrelief="flat"
        )
        self.sensitivity_scale.set(1000)
        self.sensitivity_scale.pack()

        # Cizim eylemleri
        section_label("Drawing tools")
        self.draw_button = styled_button(
            panel, "▶  START DRAWING", self.toggle_drawing,
            bg="#15803D", width=23, font_size=9
        )
        self.draw_button.pack(pady=(0, 3))

        styled_button(
            panel, "ERASER", self.activate_eraser,
            bg="#475569", width=23, font_size=8
        ).pack(pady=2)

        history_frame = tk.Frame(panel, bg=t["panel"])
        history_frame.pack(pady=2)
        styled_button(
            history_frame, "↶  UNDO", self.undo, width=10
        ).pack(side="left", padx=3)
        styled_button(
            history_frame, "↷  REDO", self.redo, width=10
        ).pack(side="left", padx=3)

        styled_button(
            panel, "CLEAR CANVAS", self.clear_canvas,
            bg="#9A3412", width=23
        ).pack(pady=2)
        styled_button(
            panel, "↓  SAVE PNG", self.save_canvas,
            bg="#166534", width=23
        ).pack(pady=2)

        # Durum bilgileri
        status_box = tk.Frame(
            panel, bg=t["panel_alt"], highlightthickness=1,
            highlightbackground=t["border"]
        )
        status_box.pack(fill="x", padx=12, pady=(6, 7))

        self.status_label = tk.Label(
            status_box, text="Selected: Mavi",
            fg="#BFDBFE", bg=t["panel_alt"],
            font=("Arial", 8, "bold")
        )
        self.status_label.pack(anchor="w", padx=9, pady=(7, 2))

        self.tracking_label = tk.Label(
            status_box, text="Tracking: Waiting",
            fg=t["muted"], bg=t["panel_alt"], font=("Arial", 8)
        )
        self.tracking_label.pack(anchor="w", padx=9, pady=2)

        self.drawing_label = tk.Label(
            status_box, text="Drawing: OFF",
            fg="#FCA5A5", bg=t["panel_alt"],
            font=("Arial", 8, "bold")
        )
        self.drawing_label.pack(anchor="w", padx=9, pady=(2, 7))

    # -------------------------
    # KLAVYE KISAYOLLARI
    # -------------------------

        # -------------------------
    # KLAVYE KISAYOLLARI
    # -------------------------

    def register_shortcuts(self):

        # Space: Çizimi başlat / durdur
        self.root.bind_all(
            "<space>",
            lambda event: (self.toggle_drawing(), "break")[1]
        )

        # Ctrl + Z: Geri al
        self.root.bind_all(
            "<Control-z>",
            lambda event: (self.undo(), "break")[1]
        )
        self.root.bind_all(
            "<Control-Z>",
            lambda event: (self.undo(), "break")[1]
        )

        # Ctrl + Y: Yinele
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
        window.geometry("430x470")
        window.resizable(False, False)
        window.configure(bg="#111B2E")

        tk.Label(
            window,
            text=f"HSV Calibration - {self.tracking_color}",
            font=("Arial", 14, "bold"),
            fg="white",
            bg="#111B2E"
        ).pack(pady=(14, 5))

        tk.Label(
            window,
            text="Kaydiricilari degistirerek takip edilecek renk araligini ayarlayin.",
            font=("Arial", 9),
            fg="#94A3B8",
            bg="#111B2E",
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
            row = tk.Frame(window, bg="#111B2E")
            row.pack(fill="x", padx=22, pady=2)

            tk.Label(
                row, text=name, width=7, anchor="w",
                fg="white", bg="#111B2E", font=("Arial", 9)
            ).pack(side="left")

            value_label = tk.Label(
                row, text=str(initial_values[name]), width=4,
                fg="#93C5FD", bg="#111B2E", font=("Arial", 9, "bold")
            )
            value_label.pack(side="right")

            scale = tk.Scale(
                row, from_=0, to=maximum, orient="horizontal",
                resolution=1, length=220, showvalue=False,
                bg="#111B2E", fg="white", troughcolor="#263852",
                highlightthickness=0, bd=0
            )
            scale.set(initial_values[name])
            scale.configure(
                command=lambda value, key=name, label=value_label:
                    self.update_hsv_calibration(key, value, label)
            )
            scale.pack(side="left", padx=5)
            self.hsv_scales[name] = scale

        buttons = tk.Frame(window, bg="#111B2E")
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
            # Kamera karesi alinamadiginda kullaniciya bilgi ver.
            if hasattr(self, "video_label"):
                self.video_label.configure(
                    image="",
                    text="CAMERA SIGNAL NOT AVAILABLE",
                    fg="#94A3B8",
                    bg="#050A13",
                    font=("Arial", 10, "bold")
                )
                self.video_label.image = None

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
