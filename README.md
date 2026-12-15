# Air Canvas – Renk Takipli Sanal Çizim Tahtası

Air Canvas, webcam aracılığıyla belirli bir renkteki nesneyi gerçek zamanlı takip ederek nesnenin hareketlerini sanal tuval üzerine aktaran bir görüntü işleme uygulamasıdır.

## Projenin Amacı

Bu projenin amacı, OpenCV kullanarak renk tabanlı nesne takibi gerçekleştirmek ve takip edilen nesnenin hareketleriyle ekranda çizim yapılmasını sağlamaktır.

## Kullanılan Teknolojiler

- Python
- OpenCV
- NumPy
- Tkinter
- Pillow

## Görüntü İşleme Yöntemleri

- BGR renk uzayından HSV renk uzayına dönüşüm
- HSV renk aralığına göre maskeleme
- Morfolojik açma (Opening) ve kapama (Closing)
- Kontur tespiti
- Görüntü momentleri ile merkez noktası hesaplama
- EMA ile koordinat yumuşatma

## Uygulama Özellikleri

- Webcam üzerinden gerçek zamanlı görüntü alma
- 8 farklı takip rengi seçeneği
- 8 farklı çizim rengi
- HSV kalibrasyon kaydırıcıları
- Farklı fırça kalınlıkları
- Silgi ve tuvali temizleme
- Geri alma (Undo) ve yineleme (Redo)
- Kontur ve merkez noktası gösterimi
- Takip hassasiyeti ayarı
- Çizimleri PNG formatında kaydetme
- Klavye kısayolları

## Uygulama Özellikleri

- Webcam üzerinden gerçek zamanlı görüntü alma
- Takip edilen nesnenin hareketlerini kamera görüntüsü üzerinde çizme
- Çizimleri ayrı sanal tuval üzerinde eş zamanlı görüntüleme
- 8 farklı takip rengi seçeneği
- 8 farklı çizim rengi
- HSV kalibrasyon kaydırıcıları
- Farklı fırça kalınlıkları
- Silgi ve tuvali temizleme
- Geri alma (Undo) ve yineleme (Redo)
- Kontur ve merkez noktası gösterimi
- Takip hassasiyeti ayarı
- Çizimleri PNG formatında kaydetme
- Klavye kısayolla

## Kurulum

Projeyi bilgisayarınıza indirdikten sonra gerekli kütüphaneleri yükleyin:

```bash
pip install -r requirements.txt
```

## Çalıştırma

Ana proje klasöründe terminal açarak aşağıdaki komutu çalıştırın:

```bash
python air_canvas.py
```

## Klavye Kısayolları

| Kısayol | İşlev                   |
| -------- | ------------------------- |
| Ctrl + Z | Geri al                   |
| Ctrl + Y | Yinele                    |
| C        | Tuvali temizle            |
| S        | Çizimi PNG olarak kaydet |

## Geliştirme Süreci

Proje geliştirilirken kamera bağlantısı, HSV renk algılama, maskeleme, morfolojik işlemler ve kontur tespiti ayrı ayrı test edilmiştir. Daha sonra bu işlemler bir araya getirilerek sanal çizim uygulaması oluşturulmuştur.

## Proje Türü

Kişisel Proje – Görüntü İşleme

## 🎬 Uygulama Demo

![Air Canvas Demo](air_canvas_demo.gif)
