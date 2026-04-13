# -*- coding: utf-8 -*-
"""
UTM Koordinat Haritası
PyQt5 + Leaflet.js  |  Zoom in/out  |  Tıkla → koordinat  |  UTM → harita
"""

import sys
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QLabel, QLineEdit, QPushButton, QComboBox, QGroupBox, QSizePolicy,
)
from PyQt5.QtCore  import Qt, QUrl, pyqtSlot, pyqtSignal, QObject, QThread
from PyQt5.QtWebEngineWidgets import QWebEngineView
from PyQt5.QtWebChannel import QWebChannel
from PyQt5.QtGui   import QFont
from pyproj import Proj
from geopy.geocoders import Nominatim


# ─────────────────────────────────────────────────────────────────────────────
#  JS ↔ Python köprüsü
# ─────────────────────────────────────────────────────────────────────────────
class Bridge(QObject):
    coordsReceived = pyqtSignal(float, float)

    @pyqtSlot(float, float)
    def onMapClick(self, lat, lng):
        self.coordsReceived.emit(lat, lng)


# ─────────────────────────────────────────────────────────────────────────────
#  Arka-plan ters jeokodlama iş parçacığı
# ─────────────────────────────────────────────────────────────────────────────
class GeoWorker(QThread):
    done = pyqtSignal(str, str)   # şehir, ülke

    def __init__(self, lat, lon):
        super().__init__()
        self.lat = lat
        self.lon = lon
        self._stop = False

    def cancel(self):
        self._stop = True

    def run(self):
        try:
            geo = Nominatim(user_agent="utm_map_pyqt5_1")
            loc = geo.reverse(f"{self.lat}, {self.lon}", language="tr", timeout=15)
            if self._stop:
                return
            if loc:
                a = loc.raw.get("address", {})
                city = (a.get("city") or a.get("town") or a.get("village")
                        or a.get("county") or a.get("state") or "—")
                self.done.emit(city, a.get("country", ""))
            else:
                self.done.emit("Bulunamadı", "")
        except Exception:
            if not self._stop:
                self.done.emit("Bulunamadı", "")


# ─────────────────────────────────────────────────────────────────────────────
#  Leaflet haritası (HTML içeriği)
# ─────────────────────────────────────────────────────────────────────────────
MAP_HTML = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  * { margin:0; padding:0; box-sizing:border-box; }
  html, body, #map { width:100%; height:100%; }
  .leaflet-popup-content-wrapper {
    border-radius: 8px;
    font-family: 'Segoe UI', Arial, sans-serif;
    font-size: 12px;
    box-shadow: 0 2px 12px rgba(0,0,0,.18);
  }
  .leaflet-popup-tip { background: #fff; }
</style>
<link  rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"/>
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<script src="qrc:///qtwebchannel/qwebchannel.js"></script>
</head>
<body>
<div id="map"></div>
<script>
  /* ── Harita ── */
  var map = L.map('map', {
    zoomControl: true,
    minZoom: 2,
    maxZoom: 18
  }).setView([20, 10], 2);

  L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> katkıcıları'
  }).addTo(map);

  /* ── İşaretçi ── */
  var marker = null;

  function placeMarker(lat, lng) {
    if (marker) {
      marker.setLatLng([lat, lng]);
    } else {
      marker = L.marker([lat, lng]).addTo(map);
    }
    marker.bindPopup(
      '<b>Enlem:</b> '  + lat.toFixed(5) + '°<br>' +
      '<b>Boylam:</b> ' + lng.toFixed(5) + '°'
    ).openPopup();
  }

  /* Python tarafından çağrılır */
  function flyToMarker(lat, lng, zoom) {
    placeMarker(lat, lng);
    map.flyTo([lat, lng], zoom || 8, { duration: 1.1, easeLinearity: 0.4 });
  }

  /* ── Qt Köprüsü ── */
  var bridge = null;
  new QWebChannel(qt.webChannelTransport, function(ch) {
    bridge = ch.objects.bridge;
  });

  map.on('click', function(e) {
    placeMarker(e.latlng.lat, e.latlng.lng);
    if (bridge) bridge.onMapClick(e.latlng.lat, e.latlng.lng);
  });
</script>
</body>
</html>
"""


# ─────────────────────────────────────────────────────────────────────────────
#  Qt Stil Sayfası
# ─────────────────────────────────────────────────────────────────────────────
STYLE = """
/* Genel zemin */
QMainWindow       { background: #EEF1F6; }
QWidget#sidePanel { background: #FFFFFF; border-left: 1px solid #DDE3EC; }

/* Grup kutuları */
QGroupBox {
    font-size: 11px; font-weight: bold; color: #2E4057;
    border: 1px solid #DDE3EC; border-radius: 9px;
    margin-top: 14px; padding: 10px 8px 8px 8px;
    background: #F9FAFC;
}
QGroupBox::title {
    subcontrol-origin: margin; subcontrol-position: top left;
    left: 10px; padding: 0 6px; background: #F9FAFC;
}

/* Etiketler */
QLabel { color: #4A5260; font-size: 11px; }

/* Metin kutuları */
QLineEdit {
    border: 1px solid #C8D0DB; border-radius: 6px;
    padding: 7px 10px; font-size: 12px;
    background: #FFFFFF; color: #2C3E50;
}
QLineEdit:focus    { border: 1.5px solid #4A7FC1; }
QLineEdit:read-only { background: #F2F4F8; color: #6B7280; }

/* Combo */
QComboBox {
    border: 1px solid #C8D0DB; border-radius: 6px;
    padding: 7px 10px; font-size: 12px;
    background: #FFFFFF; min-width: 60px;
}
QComboBox::drop-down { border: none; }
QComboBox QAbstractItemView { border: 1px solid #C8D0DB; border-radius: 4px; }

/* Birincil buton */
QPushButton#btnMark {
    background: #2E4057; color: #FFFFFF;
    border: none; border-radius: 7px;
    padding: 10px; font-size: 12px; font-weight: bold;
}
QPushButton#btnMark:hover   { background: #3D5573; }
QPushButton#btnMark:pressed { background: #1F2E3D; }
"""


# ─────────────────────────────────────────────────────────────────────────────
#  Ana Pencere
# ─────────────────────────────────────────────────────────────────────────────
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("UTM Koordinat Haritası")
        self.resize(1280, 720)
        self._worker = None
        self._build_ui()
        self._init_map()

    # ── Arayüz ──────────────────────────────────────────────────────────────
    def _build_ui(self):
        root = QWidget()
        self.setCentralWidget(root)
        hl = QHBoxLayout(root)
        hl.setContentsMargins(0, 0, 0, 0)
        hl.setSpacing(0)

        # ── Sol: Leaflet harita ──────────────────────────────────────────
        self.webview = QWebEngineView()
        self.webview.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        hl.addWidget(self.webview, stretch=7)

        # ── Sağ: Kontrol paneli ──────────────────────────────────────────
        side = QWidget()
        side.setObjectName("sidePanel")
        side.setFixedWidth(308)
        hl.addWidget(side)

        vl = QVBoxLayout(side)
        vl.setContentsMargins(18, 22, 18, 18)
        vl.setSpacing(10)

        # Başlık
        title = QLabel("Koordinat Paneli")
        title.setFont(QFont("Segoe UI", 13, QFont.Bold))
        title.setStyleSheet("color: #2E4057; margin-bottom: 2px;")
        vl.addWidget(title)

        hint = QLabel("Haritaya tıklayın ya da UTM koordinatı\ngirerek konumu işaretleyin.")
        hint.setStyleSheet("color: #AAAAAA; font-size: 10px;")
        vl.addWidget(hint)

        # ── Grup 1: Haritadan seçim ──────────────────────────────────────
        g1 = QGroupBox("📍  Seçilen Konum")
        g1l = QVBoxLayout(g1)
        g1l.setSpacing(5)

        g1l.addWidget(QLabel("Enlem (°)"))
        self.lat_box = QLineEdit()
        self.lat_box.setReadOnly(True)
        self.lat_box.setPlaceholderText("Haritaya tıklayın…")
        g1l.addWidget(self.lat_box)

        g1l.addWidget(QLabel("Boylam (°)"))
        self.lon_box = QLineEdit()
        self.lon_box.setReadOnly(True)
        self.lon_box.setPlaceholderText("Haritaya tıklayın…")
        g1l.addWidget(self.lon_box)

        vl.addWidget(g1)

        # ── Grup 2: UTM girişi ───────────────────────────────────────────
        g2 = QGroupBox("📐  UTM Koordinat Girişi")
        g2l = QVBoxLayout(g2)
        g2l.setSpacing(5)

        # Bölge + yarıküre yan yana
        row = QWidget()
        rh = QHBoxLayout(row)
        rh.setContentsMargins(0, 0, 0, 0)
        rh.setSpacing(8)

        zc = QVBoxLayout()
        zc.setSpacing(3)
        zc.addWidget(QLabel("Bölge No"))
        self.zone_box = QLineEdit()
        self.zone_box.setPlaceholderText("1 – 60")
        zc.addWidget(self.zone_box)
        rh.addLayout(zc)

        hc = QVBoxLayout()
        hc.setSpacing(3)
        hc.addWidget(QLabel("Yarıküre"))
        self.hemi_cb = QComboBox()
        self.hemi_cb.addItems(["N", "S"])
        hc.addWidget(self.hemi_cb)
        rh.addLayout(hc)

        g2l.addWidget(row)

        g2l.addWidget(QLabel("Doğu — Easting"))
        self.east_box = QLineEdit()
        self.east_box.setPlaceholderText("örn. 585074")
        g2l.addWidget(self.east_box)

        g2l.addWidget(QLabel("Kuzey — Northing"))
        self.north_box = QLineEdit()
        self.north_box.setPlaceholderText("örn. 4231743")
        g2l.addWidget(self.north_box)

        btn = QPushButton("Haritada İşaretle")
        btn.setObjectName("btnMark")
        btn.clicked.connect(self._on_mark)
        g2l.addWidget(btn)

        self.utm_err = QLabel("")
        self.utm_err.setStyleSheet("color: #D94F4F; font-size: 10px;")
        self.utm_err.setWordWrap(True)
        g2l.addWidget(self.utm_err)

        vl.addWidget(g2)

        # ── Grup 3: Yer bilgisi ──────────────────────────────────────────
        g3 = QGroupBox("🏙  Yer Bilgisi")
        g3l = QVBoxLayout(g3)
        g3l.setSpacing(3)

        self.city_lbl = QLabel("—")
        self.city_lbl.setFont(QFont("Segoe UI", 13, QFont.Bold))
        self.city_lbl.setStyleSheet("color: #2E4057;")
        self.city_lbl.setWordWrap(True)
        g3l.addWidget(self.city_lbl)

        self.country_lbl = QLabel("")
        self.country_lbl.setStyleSheet("color: #7A8494; font-size: 11px;")
        g3l.addWidget(self.country_lbl)

        self.geo_hint = QLabel("")
        self.geo_hint.setStyleSheet("color: #AAAAAA; font-size: 10px; font-style: italic;")
        g3l.addWidget(self.geo_hint)

        vl.addWidget(g3)

        vl.addStretch()

        footer = QLabel("© OpenStreetMap  ·  pyproj  ·  geopy")
        footer.setAlignment(Qt.AlignCenter)
        footer.setStyleSheet("color: #CCCCCC; font-size: 9px;")
        vl.addWidget(footer)

    # ── Harita başlatma ──────────────────────────────────────────────────────
    def _init_map(self):
        self.bridge = Bridge()
        self.bridge.coordsReceived.connect(self._on_map_click)

        self.channel = QWebChannel()
        self.channel.registerObject("bridge", self.bridge)
        self.webview.page().setWebChannel(self.channel)

        self.webview.setHtml(MAP_HTML, QUrl("qrc:///"))

    # ── Haritaya tıklandığında ───────────────────────────────────────────────
    def _on_map_click(self, lat, lng):
        self.lat_box.setText(f"{lat:.6f}")
        self.lon_box.setText(f"{lng:.6f}")
        self.utm_err.setText("")
        self._geocode(lat, lng)

    # ── UTM → harita ─────────────────────────────────────────────────────────
    def _on_mark(self):
        self.utm_err.setText("")
        try:
            zone  = int(self.zone_box.text().strip())
            hemi  = self.hemi_cb.currentText()
            east  = float(self.east_box.text().strip())
            north = float(self.north_box.text().strip())
        except ValueError:
            self.utm_err.setText("⚠  Lütfen geçerli sayısal değerler girin.")
            return

        if not (1 <= zone <= 60):
            self.utm_err.setText("⚠  Bölge numarası 1–60 arasında olmalıdır.")
            return

        try:
            p = Proj(proj="utm", zone=zone, ellps="WGS84", south=(hemi == "S"))
            lon, lat = p(east, north, inverse=True)
        except Exception as e:
            self.utm_err.setText(f"⚠  Dönüşüm hatası: {e}")
            return

        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            self.utm_err.setText("⚠  Koordinatlar geçerli aralıkta değil.")
            return

        self.lat_box.setText(f"{lat:.6f}")
        self.lon_box.setText(f"{lon:.6f}")
        self.webview.page().runJavaScript(f"flyToMarker({lat}, {lon}, 9);")
        self._geocode(lat, lon)

    # ── Ters jeokodlama ──────────────────────────────────────────────────────
    def _geocode(self, lat, lon):
        if self._worker and self._worker.isRunning():
            self._worker.cancel()
            try:
                self._worker.done.disconnect()
            except Exception:
                pass

        self.city_lbl.setText("—")
        self.country_lbl.setText("")
        self.geo_hint.setText("Aranıyor…")

        self._worker = GeoWorker(lat, lon)
        self._worker.done.connect(self._on_geo)
        self._worker.start()

    def _on_geo(self, city, country):
        self.city_lbl.setText(city)
        self.country_lbl.setText(country)
        self.geo_hint.setText("")


# ─────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(STYLE)
    win = MainWindow()
    win.show()
    sys.exit(app.exec_())
