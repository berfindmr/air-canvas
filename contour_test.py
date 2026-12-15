
import cv2
import numpy as np

camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)

lower_blue = np.array([90, 80, 50])
upper_blue = np.array([130, 255, 255])

kernel = np.ones((5, 5), np.uint8)

while True:
    ret, frame = camera.read()

    if not ret:
        break

    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

    # Mavi renk maskesi
    mask = cv2.inRange(hsv, lower_blue, upper_blue)

    # Gürültü temizleme
    mask = cv2.morphologyEx(
        mask, cv2.MORPH_OPEN, kernel
    )

    # Küçük siyah boşlukları doldurma
    mask = cv2.morphologyEx(
        mask, cv2.MORPH_CLOSE, kernel
    )

    # Konturları bul
    contours, hierarchy = cv2.findContours(
        mask,
        cv2.RETR_EXTERNAL,
        cv2.CHAIN_APPROX_SIMPLE
    )

    if contours:
        # En büyük nesneyi seç
        largest = max(contours, key=cv2.contourArea)

        area = cv2.contourArea(largest)

        if area > 1000:
            # Nesnenin merkezini hesapla
            M = cv2.moments(largest)

            if M["m00"] != 0:
                cx = int(M["m10"] / M["m00"])
                cy = int(M["m01"] / M["m00"])

                # Konturu çiz
                cv2.drawContours(
                    frame, [largest], -1,
                    (0, 255, 0), 2
                )

                # Merkez noktasını göster
                cv2.circle(
                    frame, (cx, cy),
                    7, (0, 0, 255), -1
                )

                cv2.putText(
                    frame,
                    f"Center: ({cx}, {cy})",
                    (cx + 15, cy),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6, (0, 255, 0), 2
                )

    cv2.imshow("Air Canvas - Nesne Takibi", frame)
    cv2.imshow("Temiz Maske", mask)

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

camera.release()
cv2.destroyAllWindows()
