
import cv2
import numpy as np

camera = cv2.VideoCapture(0)

if not camera.isOpened():
    print("Kamera acilamadi!")
    exit()

# Mavi renk aralığı
lower_blue = np.array([90, 80, 50])
upper_blue = np.array([130, 255, 255])

# Morfolojik işlem için kernel
kernel = np.ones((5, 5), np.uint8)

while True:
    ret, frame = camera.read()

    if not ret:
        break

    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

    # Renk maskesi
    mask = cv2.inRange(hsv, lower_blue, upper_blue)

    # Küçük gürültüleri temizle
    erosion = cv2.erode(mask, kernel, iterations=1)

    # Nesne bölgelerini genişlet
    dilation = cv2.dilate(erosion, kernel, iterations=1)

    cv2.imshow("Orijinal Maske", mask)
    cv2.imshow("Erosion", erosion)
    cv2.imshow("Dilation", dilation)

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

camera.release()
cv2.destroyAllWindows()