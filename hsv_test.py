
import cv2
import numpy as np

# Kamerayı başlat
camera = cv2.VideoCapture(0)

if not camera.isOpened():
    print("Kamera açılamadı!")
    exit()

# HSV ayar penceresi
cv2.namedWindow("HSV Ayarlari")

def nothing(x):
    pass

# HSV kaydiricilari
cv2.createTrackbar("H Min", "HSV Ayarlari", 0, 179, nothing)
cv2.createTrackbar("H Max", "HSV Ayarlari", 179, 179, nothing)

cv2.createTrackbar("S Min", "HSV Ayarlari", 50, 255, nothing)
cv2.createTrackbar("S Max", "HSV Ayarlari", 255, 255, nothing)

cv2.createTrackbar("V Min", "HSV Ayarlari", 50, 255, nothing)
cv2.createTrackbar("V Max", "HSV Ayarlari", 255, 255, nothing)

while True:

    ret, frame = camera.read()

    if not ret:
        print("Goruntu alinamadi!")
        break

    # Görüntüyü HSV renk uzayına dönüştür
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

    # Kaydırıcılardan değerleri al
    h_min = cv2.getTrackbarPos("H Min", "HSV Ayarlari")
    h_max = cv2.getTrackbarPos("H Max", "HSV Ayarlari")

    s_min = cv2.getTrackbarPos("S Min", "HSV Ayarlari")
    s_max = cv2.getTrackbarPos("S Max", "HSV Ayarlari")

    v_min = cv2.getTrackbarPos("V Min", "HSV Ayarlari")
    v_max = cv2.getTrackbarPos("V Max", "HSV Ayarlari")

    # Alt ve üst renk sınırlarını belirle
    lower = np.array([h_min, s_min, v_min])
    upper = np.array([h_max, s_max, v_max])

    # Renk maskesi oluştur
    mask = cv2.inRange(hsv, lower, upper)

    # Sadece seçilen renkleri göster
    result = cv2.bitwise_and(frame, frame, mask=mask)

    cv2.imshow("Orijinal Goruntu", frame)
    cv2.imshow("Renk Maskesi", mask)
    cv2.imshow("Algilanan Renk", result)

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

camera.release()
cv2.destroyAllWindows()
