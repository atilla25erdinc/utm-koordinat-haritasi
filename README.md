<img width="1278" height="747" alt="image" src="https://github.com/user-attachments/assets/3e7371a7-008d-4c88-80c4-f177330687e5" />


# UTM Koordinat Haritası

Dünya haritası üzerinde UTM koordinatlarını görselleştiren, tıklayarak konum seçen ve şehir adını bulan masaüstü uygulaması.

## Özellikler

- **Haritaya tıklama** – Enlem / Boylam değerleri otomatik olarak panele yazılır
- **UTM → Harita** – Bölge no, yarıküre (N/S), Easting, Northing girilerek konum haritada işaretlenir
- **Yer adı arama** – OpenStreetMap Nominatim API ile otomatik şehir / ülke gösterimi
- **Zoom in/out** – Fare tekerleği ve ± düğmeleri ile yakınlaştırma
- **PDF çıktısı** – Hazır koordinat listesini PDF olarak kaydetme (`utm_to_pdf.py`)

## Kurulum

```bash
pip install -r requirements.txt
```

> Python 3.9+ gerektirir.

## Kullanım

```bash
# Harita arayüzünü başlat
python utm_harita.py

# Koordinat listesinden PDF oluştur
python utm_to_pdf.py
```

## Bağımlılıklar

| Paket | Sürüm | Kullanım |
|-------|-------|---------|
| PyQt5 | 5.15.9 | Masaüstü GUI |
| PyQtWebEngine | 5.15.7 | Leaflet harita gömme |
| pyproj | 3.7.2 | UTM ↔ WGS84 dönüşümü |
| geopy | 2.4.1 | Ters jeokodlama (Nominatim) |
| reportlab | 4.4.10 | PDF oluşturma |

## Ekran Görüntüsü

> Uygulama; sol tarafta OpenStreetMap tabanlı etkileşimli harita, sağ tarafta koordinat giriş paneli olmak üzere iki bölümden oluşur.

## Lisans

MIT
