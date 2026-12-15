
import cv2

# Kamerayı başlat
camera = cv2.VideoCapture(0)

if not camera.isOpened():
    print("Kamera açılamadı!")
    exit()

print("Kamera başarıyla açıldı. Çıkmak için Q tuşuna bas.")

while True:
    ret, frame = camera.read()

    if not ret:
        print("Görüntü alınamadı!")
        break

    cv2.imshow("Air Canvas - Kamera Testi", frame)

    # Q tuşuna basılırsa döngüden çık
    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

camera.release()
cv2.destroyAllWindows()
