# -*- coding: utf-8 -*-
"""
UTM koordinatlarini lat/lon'a donusturur, sehir adlarini bulur
ve sonuclari PDF olarak kaydeder.
"""

import time
from pyproj import Proj
from geopy.geocoders import Nominatim
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.platypus import (
    SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import os

# ──────────────────────────────────────────────
# 1. UTM KOORDINATLARI
# ──────────────────────────────────────────────
utm_coords = [
    {"zone": 17, "hemi": "N", "easting": 371716,  "northing": 3280844},
    {"zone": 35, "hemi": "S", "easting": 456057,  "northing": 6314477},
    {"zone": 35, "hemi": "N", "easting": 585074,  "northing": 4231743},
    {"zone": 4,  "hemi": "N", "easting": 618680,  "northing": 2356510},
]

# ──────────────────────────────────────────────
# 2. UTM → LAT / LON
# ──────────────────────────────────────────────
def utm_to_latlon(zone, hemisphere, easting, northing):
    southern = hemisphere == "S"
    proj = Proj(proj="utm", zone=zone, ellps="WGS84", south=southern)
    lon, lat = proj(easting, northing, inverse=True)
    return round(lat, 6), round(lon, 6)

# ──────────────────────────────────────────────
# 3. TERS COĞRAFI KODLAMA (Nominatim)
# ──────────────────────────────────────────────
geolocator = Nominatim(user_agent="utm_city_locator_v1")

print("Koordinatlar dönüştürülüyor, şehirler aranıyor...\n")
for coord in utm_coords:
    lat, lon = utm_to_latlon(
        coord["zone"], coord["hemi"], coord["easting"], coord["northing"]
    )
    coord["lat"] = lat
    coord["lon"] = lon

    try:
        location = geolocator.reverse(
            f"{lat}, {lon}", language="tr", timeout=15
        )
        if location:
            addr = location.raw.get("address", {})
            city = (
                addr.get("city")
                or addr.get("town")
                or addr.get("village")
                or addr.get("county")
                or addr.get("state")
                or "Bilinmiyor"
            )
            country = addr.get("country", "")
            coord["city"] = f"{city}, {country}" if country else city
        else:
            coord["city"] = "Bulunamadı"
    except Exception as exc:
        print(f"  Uyarı: {exc}")
        coord["city"] = "Bulunamadı"

    utm_str = f"{coord['zone']} {coord['hemi']}  {coord['easting']}  {coord['northing']}"
    print(f"  UTM {utm_str}")
    print(f"  → Lat/Lon : {lat:.5f}, {lon:.5f}")
    print(f"  → Şehir   : {coord['city']}\n")
    time.sleep(1.1)   # Nominatim kullanım politikası

# ──────────────────────────────────────────────
# 4. TÜRKÇE FONT KAYDI
# ──────────────────────────────────────────────
FONT_PATHS = [
    r"C:\Windows\Fonts\calibri.ttf",
    r"C:\Windows\Fonts\arial.ttf",
    r"C:\Windows\Fonts\tahoma.ttf",
]
FONT_PATHS_BOLD = [
    r"C:\Windows\Fonts\calibrib.ttf",
    r"C:\Windows\Fonts\arialbd.ttf",
    r"C:\Windows\Fonts\tahomabd.ttf",
]

font_reg = next((p for p in FONT_PATHS if os.path.exists(p)), None)
font_bold = next((p for p in FONT_PATHS_BOLD if os.path.exists(p)), None)

if font_reg:
    pdfmetrics.registerFont(TTFont("TurkFont", font_reg))
    BASE_FONT = "TurkFont"
else:
    BASE_FONT = "Helvetica"

if font_bold:
    pdfmetrics.registerFont(TTFont("TurkFontBold", font_bold))
    BOLD_FONT = "TurkFontBold"
else:
    BOLD_FONT = "Helvetica-Bold"

# ──────────────────────────────────────────────
# 5. PDF OLUŞTURMA
# ──────────────────────────────────────────────
OUTPUT = r"d:\biyosistem odevler\utm_koordinatlar.pdf"

doc = SimpleDocTemplate(
    OUTPUT,
    pagesize=A4,
    rightMargin=2 * cm,
    leftMargin=2 * cm,
    topMargin=2.5 * cm,
    bottomMargin=2 * cm,
)

styles = getSampleStyleSheet()

title_style = ParagraphStyle(
    "title",
    fontName=BOLD_FONT,
    fontSize=16,
    leading=20,
    spaceAfter=6,
    alignment=1,  # center
)
subtitle_style = ParagraphStyle(
    "subtitle",
    fontName=BASE_FONT,
    fontSize=10,
    leading=14,
    spaceAfter=16,
    alignment=1,
    textColor=colors.HexColor("#555555"),
)
cell_style = ParagraphStyle(
    "cell",
    fontName=BASE_FONT,
    fontSize=10,
    leading=14,
)
cell_bold_style = ParagraphStyle(
    "cell_bold",
    fontName=BOLD_FONT,
    fontSize=10,
    leading=14,
)
note_style = ParagraphStyle(
    "note",
    fontName=BASE_FONT,
    fontSize=8,
    leading=12,
    textColor=colors.HexColor("#777777"),
    spaceBefore=20,
)

# Tablo başlıkları
header = [
    Paragraph("UTM Koordinatı", cell_bold_style),
    Paragraph("Enlem (°)", cell_bold_style),
    Paragraph("Boylam (°)", cell_bold_style),
    Paragraph("Şehir / Kasaba", cell_bold_style),
]

table_data = [header]
for coord in utm_coords:
    utm_str = f"{coord['zone']} {coord['hemi']}  {coord['easting']}  {coord['northing']}"
    table_data.append([
        Paragraph(utm_str, cell_style),
        Paragraph(f"{coord['lat']:.5f}", cell_style),
        Paragraph(f"{coord['lon']:.5f}", cell_style),
        Paragraph(coord["city"], cell_style),
    ])

col_widths = [3.8 * cm, 2.4 * cm, 2.4 * cm, 8.4 * cm]

tbl = Table(table_data, colWidths=col_widths, repeatRows=1)
tbl.setStyle(TableStyle([
    # Başlık satırı
    ("BACKGROUND",   (0, 0), (-1, 0),  colors.HexColor("#2E4057")),
    ("TEXTCOLOR",    (0, 0), (-1, 0),  colors.white),
    ("ALIGN",        (0, 0), (-1, -1), "LEFT"),
    ("VALIGN",       (0, 0), (-1, -1), "MIDDLE"),
    ("TOPPADDING",   (0, 0), (-1, -1), 7),
    ("BOTTOMPADDING",(0, 0), (-1, -1), 7),
    ("LEFTPADDING",  (0, 0), (-1, -1), 8),
    ("RIGHTPADDING", (0, 0), (-1, -1), 8),
    # Veri satırları: zebra şeritleme
    ("BACKGROUND",   (0, 1), (-1, 1),  colors.HexColor("#F0F4F8")),
    ("BACKGROUND",   (0, 2), (-1, 2),  colors.white),
    ("BACKGROUND",   (0, 3), (-1, 3),  colors.HexColor("#F0F4F8")),
    ("BACKGROUND",   (0, 4), (-1, 4),  colors.white),
    # Kenarlıklar
    ("GRID",         (0, 0), (-1, -1), 0.5, colors.HexColor("#AAAAAA")),
    ("LINEBELOW",    (0, 0), (-1, 0),  1.5, colors.HexColor("#2E4057")),
    ("BOX",          (0, 0), (-1, -1), 1,   colors.HexColor("#2E4057")),
]))

elements = [
    Paragraph("UTM Koordinatları ve Şehir Bilgileri", title_style),
    Paragraph("WGS84 elipsoidi — Nominatim / OpenStreetMap ters coğrafi kodlama", subtitle_style),
    tbl,
    Paragraph(
        "* Koordinat dönüşümü için pyproj (PROJ kütüphanesi), ters coğrafi kodlama için "
        "OpenStreetMap Nominatim servisi kullanılmıştır.",
        note_style,
    ),
]

doc.build(elements)
print(f"PDF oluşturuldu: {OUTPUT}")
