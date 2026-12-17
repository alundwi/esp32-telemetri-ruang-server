#!/usr/bin/env python3
"""Generate presentasi PowerPoint 20 slide untuk proyek Node Telemetri Ruang Server ESP32 TLS."""

from __future__ import annotations

from pathlib import Path
from typing import Iterable, Sequence

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Inches, Pt

# Direktori proyek & output
PROJECT_DIR = Path(__file__).resolve().parent.parent
OUTPUT_PPTX = PROJECT_DIR / "Presentasi_Proyek_Ruang_Server_ESP32_TLS.pptx"

# Dimensi Widescreen 16:9
SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)
TOTAL_SLIDES = 20

# Palet wajib: Hijau Tua – Putih – Abu Gelap (+ aksen semantik seperlunya)
GREEN_DARK = RGBColor(0x0F, 0x4C, 0x3A)
GREEN_MID = RGBColor(0x16, 0x6B, 0x52)
GREEN_LIGHT = RGBColor(0xE8, 0xF3, 0xEF)
GREEN_BORDER = RGBColor(0xB7, 0xD8, 0xCC)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
BG_LIGHT = RGBColor(0xF5, 0xF7, 0xF6)
ROW_ALT = RGBColor(0xF0, 0xF5, 0xF3)
GRAY_DARK = RGBColor(0x1F, 0x29, 0x37)
GRAY_MID = RGBColor(0x4B, 0x55, 0x63)
GRAY_BORDER = RGBColor(0xD1, 0xD5, 0xDB)

OK_TEXT = RGBColor(0x15, 0x80, 0x3D)
OK_BG = RGBColor(0xDC, 0xFC, 0xE7)
WARN_TEXT = RGBColor(0xB4, 0x53, 0x09)
WARN_BG = RGBColor(0xFE, 0xF3, 0xC7)
ALARM_TEXT = RGBColor(0xB9, 0x1C, 0x1C)
ALARM_BG = RGBColor(0xFE, 0xE2, 0xE2)

FONT_UI = "Segoe UI"
FONT_CODE = "Consolas"


def asset(rel_path: str) -> Path:
    path = PROJECT_DIR / rel_path
    if not path.exists():
        raise FileNotFoundError(f"Aset tidak ditemukan: {path}")
    return path


def set_slide_bg(slide, color: RGBColor) -> None:
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def set_notes(slide, text: str) -> None:
    notes_slide = slide.notes_slide
    tf = notes_slide.notes_text_frame
    tf.text = text.strip()


def add_rect(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    fill: RGBColor | None = None,
    border: RGBColor | None = None,
    border_pt: float = 1.0,
    rounded: bool = False,
):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shp = slide.shapes.add_shape(
        shape_type, Inches(left), Inches(top), Inches(width), Inches(height)
    )
    if rounded and len(shp.adjustments) > 0:
        shp.adjustments[0] = 0.04
    if fill is not None:
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill
    else:
        shp.fill.background()
    if border is not None:
        shp.line.color.rgb = border
        shp.line.width = Pt(border_pt)
    else:
        shp.line.fill.background()
    return shp


def add_card(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    fill: RGBColor = WHITE,
    border: RGBColor = GRAY_BORDER,
    border_pt: float = 1.0,
):
    return add_rect(
        slide,
        left,
        top,
        width,
        height,
        fill=fill,
        border=border,
        border_pt=border_pt,
        rounded=True,
    )


def add_textbox(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    text: str = "",
    font_size: float = 11.0,
    bold: bool = False,
    italic: bool = False,
    color: RGBColor = GRAY_DARK,
    align: PP_ALIGN = PP_ALIGN.LEFT,
    valign: MSO_ANCHOR = MSO_ANCHOR.TOP,
    font_name: str = FONT_UI,
    margin_lr: float = 0.06,
    margin_tb: float = 0.03,
):
    tb = slide.shapes.add_textbox(
        Inches(left), Inches(top), Inches(width), Inches(height)
    )
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(margin_lr)
    tf.margin_right = Inches(margin_lr)
    tf.margin_top = Inches(margin_tb)
    tf.margin_bottom = Inches(margin_tb)
    if text:
        p = tf.paragraphs[0]
        p.alignment = align
        run = p.add_run()
        run.text = text
        run.font.name = font_name
        run.font.size = Pt(font_size)
        run.font.bold = bold
        run.font.italic = italic
        run.font.color.rgb = color
    return tb


def add_bullets(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    items: Sequence[tuple[str, str] | str],
    font_size: float = 10.5,
    space_after: float = 5.0,
    text_color: RGBColor = GRAY_DARK,
    title_color: RGBColor = GREEN_DARK,
    bullet_char: str = "• ",
):
    tb = slide.shapes.add_textbox(
        Inches(left), Inches(top), Inches(width), Inches(height)
    )
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.05)
    tf.margin_right = Inches(0.05)
    tf.margin_top = Inches(0.03)
    tf.margin_bottom = Inches(0.03)
    for idx, item in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(space_after)
        p.line_spacing = 1.12
        if isinstance(item, tuple):
            lead, body = item
            r0 = p.add_run()
            r0.text = bullet_char
            r0.font.name = FONT_UI
            r0.font.size = Pt(font_size)
            r0.font.bold = True
            r0.font.color.rgb = GREEN_MID

            r1 = p.add_run()
            r1.text = lead + " "
            r1.font.name = FONT_UI
            r1.font.size = Pt(font_size)
            r1.font.bold = True
            r1.font.color.rgb = title_color

            r2 = p.add_run()
            r2.text = body
            r2.font.name = FONT_UI
            r2.font.size = Pt(font_size)
            r2.font.color.rgb = text_color
        else:
            r0 = p.add_run()
            r0.text = f"{bullet_char}{item}"
            r0.font.name = FONT_UI
            r0.font.size = Pt(font_size)
            r0.font.color.rgb = text_color
    return tb


def add_badge(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    text: str,
    bg_color: RGBColor = GREEN_LIGHT,
    text_color: RGBColor = GREEN_DARK,
    border_color: RGBColor | None = None,
    font_size: float = 9.0,
):
    shp = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE,
        Inches(left),
        Inches(top),
        Inches(width),
        Inches(height),
    )
    if len(shp.adjustments) > 0:
        shp.adjustments[0] = 0.35
    shp.fill.solid()
    shp.fill.fore_color.rgb = bg_color
    if border_color is not None:
        shp.line.color.rgb = border_color
        shp.line.width = Pt(0.75)
    else:
        shp.line.fill.background()
    tf = shp.text_frame
    tf.word_wrap = False
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = Inches(0.05)
    tf.margin_right = Inches(0.05)
    tf.margin_top = Inches(0.01)
    tf.margin_bottom = Inches(0.01)
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = text
    r.font.name = FONT_UI
    r.font.size = Pt(font_size)
    r.font.bold = True
    r.font.color.rgb = text_color
    return shp


def add_kpi_card(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    value: str,
    label: str,
    sublabel: str = "",
    accent: RGBColor = GREEN_DARK,
    bg: RGBColor = WHITE,
):
    add_card(slide, left, top, width, height, fill=bg, border=GRAY_BORDER)
    add_rect(slide, left, top, width, 0.06, fill=accent, border=None)
    add_textbox(
        slide,
        left + 0.08,
        top + 0.10,
        width - 0.16,
        0.38,
        value,
        font_size=17.0,
        bold=True,
        color=accent,
        align=PP_ALIGN.LEFT,
        margin_lr=0.02,
        margin_tb=0.0,
    )
    add_textbox(
        slide,
        left + 0.08,
        top + 0.48,
        width - 0.16,
        0.24,
        label,
        font_size=9.5,
        bold=True,
        color=GRAY_DARK,
        align=PP_ALIGN.LEFT,
        margin_lr=0.02,
        margin_tb=0.0,
    )
    if sublabel:
        add_textbox(
            slide,
            left + 0.08,
            top + 0.71,
            width - 0.16,
            height - 0.74,
            sublabel,
            font_size=8.3,
            color=GRAY_MID,
            align=PP_ALIGN.LEFT,
            margin_lr=0.02,
            margin_tb=0.0,
        )


def add_image_fit(
    slide,
    rel_path: str,
    left: float,
    top: float,
    max_w: float,
    max_h: float,
    caption: str | None = None,
    border: bool = True,
    bg_color: RGBColor = WHITE,
):
    img_path = asset(rel_path)
    caption_h = 0.25 if caption else 0.0
    pad = 0.04
    avail_w = max(0.2, max_w - 2 * pad)
    avail_h = max(0.2, max_h - caption_h - 2 * pad)

    with Image.open(img_path) as im:
        iw, ih = im.size
    ratio = iw / ih
    box_ratio = avail_w / avail_h

    if ratio >= box_ratio:
        draw_w = avail_w
        draw_h = avail_w / ratio
    else:
        draw_h = avail_h
        draw_w = avail_h * ratio

    draw_x = left + pad + (avail_w - draw_w) / 2.0
    draw_y = top + pad + (avail_h - draw_h) / 2.0

    if border:
        add_rect(
            slide,
            left,
            top,
            max_w,
            max_h,
            fill=bg_color,
            border=GRAY_BORDER,
            border_pt=1.0,
            rounded=False,
        )

    slide.shapes.add_picture(
        str(img_path),
        Inches(draw_x),
        Inches(draw_y),
        width=Inches(draw_w),
        height=Inches(draw_h),
    )

    if caption:
        add_textbox(
            slide,
            left + 0.04,
            top + max_h - caption_h,
            max_w - 0.08,
            caption_h - 0.02,
            caption,
            font_size=8.2,
            italic=True,
            color=GRAY_MID,
            align=PP_ALIGN.CENTER,
            valign=MSO_ANCHOR.MIDDLE,
            margin_lr=0.02,
            margin_tb=0.0,
        )


def set_cell_border(cell, color_hex: str = "D1D5DB", width_emu: str = "6350") -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    for tag in ("a:lnL", "a:lnR", "a:lnT", "a:lnB"):
        existing = tcPr.find(qn(tag))
        if existing is not None:
            tcPr.remove(existing)
        ln = OxmlElement(tag)
        ln.set("w", width_emu)
        ln.set("cap", "flat")
        ln.set("cmpd", "sng")
        ln.set("algn", "ctr")
        solidFill = OxmlElement("a:solidFill")
        srgbClr = OxmlElement("a:srgbClr")
        srgbClr.set("val", color_hex)
        solidFill.append(srgbClr)
        ln.append(solidFill)
        prstDash = OxmlElement("a:prstDash")
        prstDash.set("val", "solid")
        ln.append(prstDash)
        tcPr.append(ln)


def add_styled_table(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    headers: Sequence[str],
    rows: Sequence[Sequence[str]],
    col_widths: Sequence[float],
    font_size: float = 9.0,
    header_font_size: float | None = None,
    center_cols: Iterable[int] = (),
):
    n_rows = len(rows) + 1
    n_cols = len(headers)
    table_shape = slide.shapes.add_table(
        n_rows, n_cols, Inches(left), Inches(top), Inches(width), Inches(height)
    )
    tbl = table_shape.table
    tbl.first_row = True
    tbl.horz_banding = False

    total_w = sum(col_widths)
    for idx, cw in enumerate(col_widths):
        tbl.columns[idx].width = Inches(width * (cw / total_w))

    hdr_sz = header_font_size if header_font_size is not None else font_size + 0.3
    center_set = set(center_cols)

    # Header row
    for c_idx, h_text in enumerate(headers):
        cell = tbl.cell(0, c_idx)
        cell.fill.solid()
        cell.fill.fore_color.rgb = GREEN_DARK
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        cell.margin_left = Inches(0.06)
        cell.margin_right = Inches(0.06)
        cell.margin_top = Inches(0.03)
        cell.margin_bottom = Inches(0.03)
        set_cell_border(cell, "0F4C3A", "6350")
        tf = cell.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER if c_idx in center_set else PP_ALIGN.LEFT
        r = p.add_run()
        r.text = h_text
        r.font.name = FONT_UI
        r.font.size = Pt(hdr_sz)
        r.font.bold = True
        r.font.color.rgb = WHITE

    # Data rows
    for r_idx, row in enumerate(rows, start=1):
        bg = WHITE if r_idx % 2 == 1 else ROW_ALT
        for c_idx, val in enumerate(row):
            cell = tbl.cell(r_idx, c_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = bg
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = Inches(0.06)
            cell.margin_right = Inches(0.06)
            cell.margin_top = Inches(0.025)
            cell.margin_bottom = Inches(0.025)
            set_cell_border(cell, "D1D5DB", "6350")
            tf = cell.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            p.alignment = PP_ALIGN.CENTER if c_idx in center_set else PP_ALIGN.LEFT
            r = p.add_run()
            r.text = str(val)
            r.font.name = FONT_UI
            r.font.size = Pt(font_size)
            upper_v = str(val).upper()
            if upper_v in ("LULUS", "PASS", "100% IDENTIK", "IDENTIK"):
                r.font.bold = True
                r.font.color.rgb = OK_TEXT
            elif c_idx == 0:
                r.font.bold = True
                r.font.color.rgb = GRAY_DARK
            else:
                r.font.color.rgb = GRAY_DARK
    return table_shape


def setup_content_slide(
    prs: Presentation, title: str, section_tag: str, slide_num: int
):
    blank_layout = prs.slide_layouts[6]
    slide = prs.slides.add_slide(blank_layout)
    set_slide_bg(slide, BG_LIGHT)

    # Top header bar hijau tua
    add_rect(slide, 0.0, 0.0, 13.333, 0.82, fill=GREEN_DARK, border=None)
    # Aksen tipis di bawah header
    add_rect(slide, 0.0, 0.82, 13.333, 0.04, fill=GREEN_MID, border=None)

    # Judul slide
    add_textbox(
        slide,
        0.45,
        0.10,
        9.95,
        0.62,
        title,
        font_size=20.0,
        bold=True,
        color=WHITE,
        valign=MSO_ANCHOR.MIDDLE,
    )

    # Pill tag kanan atas
    add_badge(
        slide,
        10.55,
        0.21,
        2.35,
        0.40,
        section_tag,
        bg_color=GREEN_MID,
        text_color=WHITE,
        border_color=GREEN_BORDER,
        font_size=9.5,
    )

    # Footer separator & label
    add_rect(slide, 0.45, 7.12, 12.43, 0.015, fill=GRAY_BORDER, border=None)
    add_textbox(
        slide,
        0.45,
        7.16,
        9.5,
        0.26,
        "Proyek Telemetri Ruang Server ESP32 (MQTT TLS + ACL + Web OTA) — PENS",
        font_size=8.5,
        color=GRAY_MID,
        valign=MSO_ANCHOR.MIDDLE,
        margin_tb=0.0,
    )
    add_textbox(
        slide,
        10.8,
        7.16,
        2.08,
        0.26,
        f"Slide {slide_num} / {TOTAL_SLIDES}",
        font_size=8.5,
        bold=True,
        color=GREEN_DARK,
        align=PP_ALIGN.RIGHT,
        valign=MSO_ANCHOR.MIDDLE,
        margin_tb=0.0,
    )
    return slide


def build_presentation() -> Path:
    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H

    # =========================================================================
    # SLIDE 1 — COVER
    # =========================================================================
    s1 = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(s1, BG_LIGHT)

    # Panel kiri hijau tua
    add_rect(s1, 0.0, 0.0, 7.35, 7.5, fill=GREEN_DARK, border=None)
    add_rect(s1, 7.35, 0.0, 0.08, 7.5, fill=GREEN_MID, border=None)

    add_badge(
        s1,
        0.55,
        0.55,
        3.95,
        0.38,
        "WORKSHOP MIKROPROSESOR & ANTAR MUKA",
        bg_color=GREEN_MID,
        text_color=WHITE,
        border_color=GREEN_BORDER,
        font_size=9.5,
    )

    add_textbox(
        s1,
        0.55,
        1.18,
        6.45,
        2.15,
        "Implementasi Node Telemetri Ruang Server Terenkripsi (MQTT over TLS) dengan Topic ACL, Store-and-Forward, dan Web OTA Berbasis ESP32",
        font_size=24.0,
        bold=True,
        color=WHITE,
        margin_lr=0.0,
    )

    add_textbox(
        s1,
        0.55,
        3.48,
        6.4,
        0.55,
        "Program Studi Teknik Telekomunikasi — Politeknik Elektronika Negeri Surabaya (PENS)\nSemester 7 • Evaluasi Sistem & Verifikasi End-to-End",
        font_size=11.5,
        color=GREEN_LIGHT,
        margin_lr=0.0,
    )

    # Metadata chips
    chips = [
        ("Node: SERVER01", 0.55),
        ("Firmware: 1.0.1-tls", 2.05),
        ("TLSv1.2 :8883", 3.85),
        ("10/10 Uji Lulus", 5.30),
    ]
    for label, cx in chips:
        add_badge(
            s1,
            cx,
            4.25,
            1.40 if "Firmware" not in label else 1.70,
            0.34,
            label,
            bg_color=WHITE,
            text_color=GREEN_DARK,
            font_size=9.0,
        )

    # Kotak identitas kelompok di kiri bawah
    add_card(s1, 0.55, 4.92, 6.35, 1.95, fill=GREEN_MID, border=GREEN_BORDER)
    add_textbox(
        s1,
        0.72,
        5.04,
        6.0,
        0.30,
        "IDENTITAS PENGEMBANGAN & PENGUJIAN",
        font_size=9.5,
        bold=True,
        color=GREEN_LIGHT,
        margin_lr=0.0,
    )
    add_textbox(
        s1,
        0.72,
        5.36,
        6.0,
        1.40,
        "• Perangkat: ESP32 DevKit (COM8) + Mosquitto 2.1.2 + Python Monitor/Dashboard\n"
        "• Cakupan Uji: Keamanan (TLS/ACL), Integritas Paket, Kinerja Jarak & Interval,\n"
        "  Fault Injection, Web OTA, Uji Kontinu 30 Menit, & Uji Repeatability\n"
        "• Kelompok / Anggota: [Isi Nama & NRP Anggota Kelompok]",
        font_size=10.0,
        color=WHITE,
        margin_lr=0.0,
    )

    # Panel kanan kartu visual
    add_card(s1, 7.68, 0.42, 5.20, 3.25, fill=WHITE, border=GRAY_BORDER)
    add_image_fit(
        s1,
        "docs/rangkaian_esp32_hd.png",
        7.76,
        0.48,
        5.04,
        3.12,
        caption="Gambar 1. Rangkaian Node Fisik ESP32 (SERVER01)",
        border=False,
    )

    add_card(s1, 7.68, 3.85, 5.20, 3.23, fill=WHITE, border=GRAY_BORDER)
    add_image_fit(
        s1,
        "asset screnshoot/tampilan daashboard LIVE.jpg",
        7.76,
        3.91,
        5.04,
        3.10,
        caption="Live Web Dashboard Monitoring & Kendali Dua Arah",
        border=False,
    )

    set_notes(
        s1,
        "Selamat pagi/siang. Pada presentasi ini kami memaparkan implementasi dan hasil pengujian lengkap node telemetri ruang server SERVER01 berbasis ESP32 dengan MQTT over TLS, Topic ACL, Store-and-Forward LittleFS, dan Web OTA update, termasuk hasil uji repeatability oleh penguji independen.",
    )

    # =========================================================================
    # SLIDE 2 — LATAR BELAKANG, MASALAH TERUKUR & TUJUAN
    # =========================================================================
    s2 = setup_content_slide(
        prs, "Latar Belakang, Masalah Terukur & Tujuan Proyek", "PENDAHULUAN", 2
    )

    add_textbox(
        s2,
        0.45,
        1.02,
        5.9,
        0.35,
        "3 Masalah Utama Monitoring Ruang Server via Wi-Fi",
        font_size=13.5,
        bold=True,
        color=GREEN_DARK,
    )

    problems = [
        (
            "1. Kebocoran Payload & Kredensial (Port 1883)",
            "Komunikasi MQTT standar tanpa enkripsi mengirim data suhu, status pintu, serta username/password dalam format plain text yang mudah disadap (sniffing) pada jaringan Wi-Fi.",
            ALARM_TEXT,
        ),
        (
            "2. Injeksi Perintah & Data Ilegal Tanpa ACL",
            "Tanpa autentikasi klien dan Topic Access Control List (ACL), pihak tak berwenang dapat mempublikasikan data telemetri palsu atau mengirim perintah aktuator berbahaya.",
            WARN_TEXT,
        ),
        (
            "3. Kehilangan Data & Mikrokontroler Hang Saat Gangguan",
            "Koneksi broker atau Access Point yang terputus memicu blokade loop (hang) dan hilangnya sampel telemetri jika tidak dilengkapi exponential backoff dan buffering lokal non-volatile.",
            GREEN_DARK,
        ),
    ]
    for idx, (ptitle, pbody, pcol) in enumerate(problems):
        cy = 1.45 + idx * 1.82
        add_card(s2, 0.45, cy, 5.95, 1.65, fill=WHITE, border=GRAY_BORDER)
        add_rect(s2, 0.45, cy, 0.10, 1.65, fill=pcol, border=None)
        add_textbox(
            s2,
            0.66,
            cy + 0.12,
            5.6,
            0.34,
            ptitle,
            font_size=12.0,
            bold=True,
            color=pcol,
        )
        add_textbox(
            s2,
            0.66,
            cy + 0.48,
            5.6,
            1.05,
            pbody,
            font_size=10.2,
            color=GRAY_DARK,
        )

    # Kanan: 5 Tujuan Proyek
    add_card(s2, 6.65, 1.02, 6.23, 5.75, fill=WHITE, border=GRAY_BORDER)
    add_rect(s2, 6.65, 1.02, 6.23, 0.48, fill=GREEN_LIGHT, border=GREEN_BORDER)
    add_textbox(
        s2,
        6.82,
        1.08,
        5.9,
        0.36,
        "5 Tujuan Proyek (End-to-End Terukur)",
        font_size=13.0,
        bold=True,
        color=GREEN_DARK,
        valign=MSO_ANCHOR.MIDDLE,
    )

    goals = [
        (
            "01",
            "Sistem Embedded Terintegrasi",
            "Menghasilkan node ruang server berbasis ESP32 fisik yang bekerja end-to-end dari akuisisi sensor hingga dashboard monitoring dan kendali dua arah.",
        ),
        (
            "02",
            "Keamanan Transport & Akses",
            "Membuktikan proteksi data menggunakan enkripsi TLS (tanpa setInsecure()), autentikasi kredensial, dan penegakan Topic ACL pada broker Mosquitto.",
        ),
        (
            "03",
            "Ketahanan & Persistensi Data",
            "Menunjukkan ketahanan terhadap gangguan melalui Exponential Backoff, Store-and-Forward pada LittleFS, Last Will, dan penyimpanan NVS Preferences.",
        ),
        (
            "04",
            "Pemeliharaan Nirkabel (Web OTA)",
            "Mengimplementasikan pembaruan firmware jarak jauh terautentikasi (HTTP Basic Auth) pada skema partisi flash dual-OTA.",
        ),
        (
            "05",
            "Evaluasi Kuantitatif & Repeatability",
            "Mengukur ACK RTT, jitter, message rate, RSSI, integritas paket pada variasi jarak/interval, serta membuktikan repeatability oleh penguji lain.",
        ),
    ]
    for idx, (num, gtitle, gdesc) in enumerate(goals):
        gy = 1.66 + idx * 1.0
        add_badge(
            s2,
            6.85,
            gy + 0.04,
            0.44,
            0.36,
            num,
            bg_color=GREEN_DARK,
            text_color=WHITE,
            font_size=10.0,
        )
        add_textbox(
            s2,
            7.40,
            gy,
            5.30,
            0.26,
            gtitle,
            font_size=11.0,
            bold=True,
            color=GREEN_DARK,
            margin_tb=0.0,
        )
        add_textbox(
            s2,
            7.40,
            gy + 0.27,
            5.30,
            0.62,
            gdesc,
            font_size=9.5,
            color=GRAY_MID,
            margin_tb=0.0,
        )

    set_notes(
        s2,
        "Slide ini merangkum latar belakang masalah monitoring ruang server serta lima tujuan utama proyek sesuai modul praktikum: sistem end-to-end, keamanan TLS+ACL, resiliensi LittleFS+backoff, Web OTA, dan evaluasi kinerja kuantitatif termasuk uji repeatability.",
    )

    # =========================================================================
    # SLIDE 3 — ARSITEKTUR END-TO-END & TOPOLOGI JARINGAN
    # =========================================================================
    s3 = setup_content_slide(
        prs, "Arsitektur Sistem End-to-End & Topologi Jaringan", "ARSITEKTUR", 3
    )

    # Container diagram vektor
    add_card(s3, 0.45, 1.02, 12.43, 3.82, fill=WHITE, border=GRAY_BORDER)
    add_textbox(
        s3,
        0.65,
        1.10,
        12.0,
        0.30,
        "Topologi Star WLAN 2,4 GHz (172.20.10.0/28) — Alur Telemetri & Kendali Dua Arah",
        font_size=12.0,
        bold=True,
        color=GREEN_DARK,
    )

    # Blok 1: Sensor & Aktuator
    add_card(s3, 0.68, 1.62, 2.35, 2.78, fill=GREEN_LIGHT, border=GREEN_BORDER)
    add_textbox(
        s3,
        0.78,
        1.72,
        2.15,
        0.34,
        "Sensor & Aktuator",
        font_size=11.5,
        bold=True,
        color=GREEN_DARK,
        align=PP_ALIGN.CENTER,
    )
    add_textbox(
        s3,
        0.78,
        2.12,
        2.15,
        2.15,
        "• Potensiometer 10 kΩ\n  GPIO34 (ADC1) → 15–45 °C\n\n"
        "• Push Button Tactile\n  GPIO27 → Status Pintu\n\n"
        "• LED Merah + 220–330 Ω\n  GPIO25 → Alarm / Aktor",
        font_size=9.3,
        color=GRAY_DARK,
    )

    # Panah 1 -> 2
    arr1 = s3.shapes.add_shape(
        MSO_SHAPE.RIGHT_ARROW, Inches(3.10), Inches(2.85), Inches(0.36), Inches(0.30)
    )
    arr1.fill.solid()
    arr1.fill.fore_color.rgb = GREEN_MID
    arr1.line.fill.background()

    # Blok 2: ESP32 Node
    add_card(s3, 3.52, 1.52, 2.85, 3.00, fill=GREEN_DARK, border=GREEN_DARK)
    add_textbox(
        s3,
        3.64,
        1.62,
        2.61,
        0.42,
        "ESP32 Node (SERVER01)\nIP: 172.20.10.2 | FW: 1.0.1-tls",
        font_size=10.5,
        bold=True,
        color=WHITE,
        align=PP_ALIGN.CENTER,
    )
    add_textbox(
        s3,
        3.66,
        2.14,
        2.58,
        2.26,
        "• Sampling millis() non-blocking\n"
        "• NVS Preferences (interval, boots)\n"
        "• LittleFS Buffer (/telemetry.log, 64 KB)\n"
        "• Exponential Backoff (1s → 30s)\n"
        "• WiFiClientSecure + ROOT_CA\n"
        "• Web OTA Server (:80 Basic Auth)",
        font_size=9.2,
        color=GREEN_LIGHT,
    )

    # Panah 2 <-> 3 (via AP 2.4 GHz)
    add_textbox(
        s3,
        6.40,
        2.15,
        1.45,
        0.45,
        "MQTT TLS :8883\nUpstream (QoS 0)",
        font_size=8.3,
        bold=True,
        color=GREEN_DARK,
        align=PP_ALIGN.CENTER,
    )
    arr2 = s3.shapes.add_shape(
        MSO_SHAPE.RIGHT_ARROW, Inches(6.55), Inches(2.60), Inches(1.15), Inches(0.24)
    )
    arr2.fill.solid()
    arr2.fill.fore_color.rgb = GREEN_DARK
    arr2.line.fill.background()

    add_badge(
        s3,
        6.45,
        2.92,
        1.35,
        0.34,
        "AP 2,4 GHz (.1)",
        bg_color=WARN_BG,
        text_color=WARN_TEXT,
        border_color=WARN_TEXT,
        font_size=8.5,
    )

    arr3 = s3.shapes.add_shape(
        MSO_SHAPE.LEFT_ARROW, Inches(6.55), Inches(3.34), Inches(1.15), Inches(0.24)
    )
    arr3.fill.solid()
    arr3.fill.fore_color.rgb = GRAY_MID
    arr3.line.fill.background()
    add_textbox(
        s3,
        6.40,
        3.60,
        1.45,
        0.45,
        "Command (QoS 1)\nLED / INTERVAL / PING",
        font_size=8.3,
        bold=True,
        color=GRAY_MID,
        align=PP_ALIGN.CENTER,
    )

    # Blok 3: Mosquitto Broker
    add_card(s3, 7.90, 1.52, 2.35, 3.00, fill=WHITE, border=GREEN_DARK, border_pt=1.5)
    add_rect(s3, 7.90, 1.52, 2.35, 0.48, fill=GREEN_MID, border=None)
    add_textbox(
        s3,
        7.95,
        1.56,
        2.25,
        0.40,
        "Mosquitto Broker 2.1.2\n172.20.10.4",
        font_size=10.2,
        bold=True,
        color=WHITE,
        align=PP_ALIGN.CENTER,
        valign=MSO_ANCHOR.MIDDLE,
    )
    add_textbox(
        s3,
        8.02,
        2.10,
        2.12,
        2.32,
        "• Listener :8883 (TLSv1.2)\n"
        "• Listener :1883 (Plain pembanding)\n"
        "• allow_anonymous false\n"
        "• passwd.txt (3 akun)\n"
        "• mosquitto_acl.txt\n"
        "• Retained /status & Last Will",
        font_size=9.1,
        color=GRAY_DARK,
    )

    # Panah 3 -> 4
    arr4 = s3.shapes.add_shape(
        MSO_SHAPE.LEFT_RIGHT_ARROW, Inches(10.30), Inches(2.85), Inches(0.38), Inches(0.28)
    )
    arr4.fill.solid()
    arr4.fill.fore_color.rgb = GREEN_MID
    arr4.line.fill.background()

    # Blok 4: Monitor, Dashboard & Penguji
    add_card(s3, 10.74, 1.52, 1.96, 1.42, fill=GREEN_LIGHT, border=GREEN_BORDER)
    add_textbox(
        s3,
        10.82,
        1.60,
        1.80,
        1.28,
        "Host Monitor (.4)\n• web_dashboard.py\n• recovery_monitor.py\n• analyze_results.py\n• CSV & Grafik PNG",
        font_size=8.8,
        bold=False,
        color=GRAY_DARK,
    )

    add_card(s3, 10.74, 3.10, 1.96, 1.42, fill=WHITE, border=GREEN_MID, border_pt=1.2)
    add_textbox(
        s3,
        10.82,
        3.18,
        1.80,
        1.28,
        "Laptop Penguji (.3)\n• Uji Repeatability\n• Klien ama_operator\n• TLS ca.crt :8883\n• Output hw_repeat.csv",
        font_size=8.8,
        color=GRAY_DARK,
    )

    # Tabel ringkasan parameter kritis di bagian bawah
    add_styled_table(
        s3,
        0.45,
        5.00,
        12.43,
        1.96,
        ["Parameter Sistem", "Konfigurasi Aktual", "Peran dalam Sistem"],
        [
            [
                "Topologi & Frekuensi",
                "Star — Wi-Fi 2,4 GHz STA (Gateway 172.20.10.1)",
                "ESP32 klasik wajib 2,4 GHz; broker terpusat menegakkan ACL & retained state.",
            ],
            [
                "Port & Enkripsi",
                "8883 (TLSv1.2 ECDHE-RSA-AES256-GCM-SHA384) | 1883 (Plain) | 80 (OTA)",
                "Menjamin kerahasiaan payload + pembuktian overhead Wireshark 1883 vs 8883.",
            ],
            [
                "Interval & Keep-Alive",
                "Default 2000 ms (dinamis 500–60000 ms via NVS), Keep-Alive 30 s",
                "Memungkinkan adaptasi bandwidth & deteksi putus mendadak via Last Will.",
            ],
            [
                "Partisi & Buffer",
                "Minimal SPIFFS (dual-OTA 1,9 MB + LittleFS 190 KB), batas log 64 KB",
                "Mendukung pembaruan OTA nirkabel dan buffering data saat jaringan mati.",
            ],
        ],
        [2.6, 4.6, 5.2],
        font_size=8.8,
    )

    set_notes(
        s3,
        "Sistem menggunakan topologi Star berbasis Wi-Fi 2,4 GHz. Node ESP32 pada IP 172.20.10.2 berkomunikasi terenkripsi TLS port 8883 ke broker Mosquitto di laptop server 172.20.10.4. Laptop penguji kedua pada IP 172.20.10.3 juga dapat terhubung sebagai ama_operator untuk uji repeatability.",
    )

    # =========================================================================
    # SLIDE 4 — RANGKAIAN HARDWARE & PEMETAAN PIN
    # =========================================================================
    s4 = setup_content_slide(
        prs, "Rangkaian Hardware & Spesifikasi Pin Node (SERVER01)", "HARDWARE", 4
    )

    add_card(s4, 0.45, 1.02, 7.25, 5.85, fill=WHITE, border=GRAY_BORDER)
    add_image_fit(
        s4,
        "docs/rangkaian_esp32_hd.png",
        0.55,
        1.10,
        7.05,
        5.68,
        caption="Gambar 1. Rangkaian Node ESP32 Fisik (Potensiometer GPIO34, Push Button GPIO27, LED GPIO25)",
        border=False,
    )

    add_styled_table(
        s4,
        7.90,
        1.02,
        4.98,
        3.55,
        ["Komponen", "Pin ESP32", "Fungsi & Batas"],
        [
            [
                "Potensiometer 10 kΩ",
                "GPIO34 (ADC1), 3V3, GND",
                "Simulasi suhu 15,00–45,00 °C (WARN ≥ 32 °C, ALARM ≥ 38 °C)",
            ],
            [
                "Push Button Tactile",
                "GPIO27 (INPUT_PULLUP) ↔ GND",
                "Simulasi pintu rak (door=1 aktif LOW saat tombol ditekan)",
            ],
            [
                "LED Merah + 220–330 Ω",
                "GPIO25 → GND",
                "Indikator bahaya/aktuator (otomatis ALARM/door=1 atau command)",
            ],
            [
                "ESP32 DevKit (4 MB)",
                "UART COM8 / Wi-Fi 2,4 GHz",
                "Partition Scheme: Minimal SPIFFS (dual-OTA + LittleFS)",
            ],
        ],
        [1.55, 1.45, 1.98],
        font_size=8.8,
    )

    # Callout catatan teknis
    add_card(s4, 7.90, 4.74, 4.98, 2.13, fill=GREEN_LIGHT, border=GREEN_BORDER)
    add_textbox(
        s4,
        8.08,
        4.84,
        4.62,
        0.30,
        "Catatan Keputusan Desain Hardware:",
        font_size=11.0,
        bold=True,
        color=GREEN_DARK,
    )
    add_bullets(
        s4,
        8.06,
        5.16,
        4.66,
        1.65,
        [
            ("Mengapa GPIO34 (ADC1):", "Pin ADC2 pada ESP32 klasik berkonflik dengan driver Wi-Fi; ADC1 tetap stabil saat transmisi TLS aktif."),
            ("Proteksi Tegangan 3,3 V:", "Potensiometer wajib dicatu dari 3V3 (jangan 5V/VIN) agar input ADC tidak melebihi batas 3,3 V."),
            ("Skema Minimal SPIFFS:", "Wajib dipilih agar tersedia dua slot OTA; skema Huge APP akan menggagalkan Web OTA."),
        ],
        font_size=9.2,
        space_after=4.0,
    )

    set_notes(
        s4,
        "Pada sisi hardware, digunakan tiga periferal utama: potensiometer 10 kOhm di GPIO34 (ADC1), push button di GPIO27 dengan INPUT_PULLUP, dan LED indikator bahaya di GPIO25. Pemilihan ADC1 sangat krusial agar pembacaan analog tidak terganggu saat Wi-Fi aktif.",
    )

    # =========================================================================
    # SLIDE 5 — DESAIN FIRMWARE, SKEMA JSON & VALIDASI
    # =========================================================================
    s5 = setup_content_slide(
        prs, "Desain Firmware, Skema Payload JSON & Validasi", "FIRMWARE & DATA", 5
    )

    add_card(s5, 0.45, 1.02, 6.20, 3.05, fill=WHITE, border=GRAY_BORDER)
    add_textbox(
        s5,
        0.62,
        1.10,
        5.85,
        0.30,
        "Arsitektur Firmware Non-Blocking (ServerNode.ino)",
        font_size=12.0,
        bold=True,
        color=GREEN_DARK,
    )
    add_bullets(
        s5,
        0.60,
        1.45,
        5.90,
        2.55,
        [
            ("Akuisisi Non-Blocking:", "Penjadwalan berbasis millis(); pembacaan suhu, tombol, dan LED tetap responsif meski jaringan terputus."),
            ("Persistensi NVS & LittleFS:", "Preferences menyimpan boot_count & sample_interval_ms; LittleFS /telemetry.log (maks 64 KB) menampung data offline."),
            ("Exponential Backoff:", "Jeda reconnect Wi-Fi/MQTT meningkat bertahap 1s → 2s → 4s → 8s → 16s → 30s agar tidak memicu badai koneksi."),
            ("Keamanan TLS & OTA:", "Menggunakan WiFiClientSecure::setCACert(ROOT_CA) tanpa setInsecure(), plus Web OTA port 80 (HTTP Basic Auth)."),
        ],
        font_size=9.4,
        space_after=5.0,
    )

    add_styled_table(
        s5,
        0.45,
        4.22,
        6.20,
        2.68,
        ["Topik MQTT (pens/ama/resilient/SERVER01/...)", "Arah & QoS", "Fungsi"],
        [
            [".../telemetry", "Node → Broker (QoS 0)", "Data sensor JSON 12 field periodik"],
            [".../status (retained)", "Node → Broker (QoS 0)", "JSON health 10s & Last Will \"offline\""],
            [".../command", "Monitor → Node (QoS 1)", "LED=1/0/AUTO, INTERVAL, PING, FLUSH"],
            [".../ack", "Node → Monitor (QoS 0)", "Konfirmasi eksekusi & hitung ACK RTT"],
        ],
        [2.65, 1.45, 2.10],
        font_size=8.6,
    )

    # Kanan atas: Kotak JSON gelap
    add_card(s5, 6.85, 1.02, 6.03, 3.30, fill=GRAY_DARK, border=GREEN_DARK)
    add_badge(
        s5,
        7.02,
        1.12,
        3.20,
        0.30,
        "Payload /telemetry (12 Field Wajib)",
        bg_color=GREEN_MID,
        text_color=WHITE,
        font_size=8.8,
    )
    json_sample = (
        '{\n'
        '  "node": "SERVER01",    "seq": 101,\n'
        '  "uptime_ms": 215442,   "boot_count": 2,\n'
        '  "pot_adc": 2048,       "temp_c": 30.00,\n'
        '  "door": 0,             "led": 0,\n'
        '  "rssi": -55,           "free_heap": 210000,\n'
        '  "status": "OK",        "err": "NONE"\n'
        '}'
    )
    add_textbox(
        s5,
        7.02,
        1.48,
        5.70,
        2.05,
        json_sample,
        font_size=10.2,
        color=GREEN_LIGHT,
        font_name=FONT_CODE,
    )
    add_textbox(
        s5,
        7.02,
        3.56,
        5.70,
        0.68,
        "Validasi receiver (recovery_monitor.py): memeriksa 12 field, rentang pot_adc (0..4095), temp_c (10..60), status (OK/WARN/ALARM), serta deteksi gap/duplicate/out-of-order/reboot.",
        font_size=8.5,
        color=GRAY_BORDER,
    )

    # Kanan bawah: Screenshot serial monitor online
    add_image_fit(
        s5,
        "asset screnshoot/serial monitor untuk cek koneksi hardware ke broker mqtt sudah terhubung.jpg",
        6.85,
        4.46,
        6.03,
        2.44,
        caption="Serial Monitor ESP32: Wi-Fi terhubung, LittleFS mounted, & MQTT TLS online",
        border=True,
    )

    set_notes(
        s5,
        "Firmware memakai arsitektur non-blocking berbasis millis sehingga akuisisi sensor tidak terhenti saat terjadi gangguan jaringan. Payload telemetri berbentuk JSON 12 field yang self-describing dan divalidasi langsung oleh recovery_monitor.py pada sisi penerima.",
    )

    # =========================================================================
    # SLIDE 6 — UJI KEAMANAN 1A: ENKRIPSI TLS 1883 vs 8883 (UJI #5)
    # =========================================================================
    s6 = setup_content_slide(
        prs, "Uji Keamanan 1A: Enkripsi Wireshark Port 1883 vs 8883", "KEAMANAN TLS", 6
    )

    # Kartu kiri: Plain 1883
    add_card(s6, 0.45, 1.02, 6.08, 4.48, fill=WHITE, border=GRAY_BORDER)
    add_badge(
        s6,
        0.62,
        1.12,
        2.55,
        0.32,
        "MQTT Plain (Port 1883)",
        bg_color=ALARM_BG,
        text_color=ALARM_TEXT,
        border_color=ALARM_TEXT,
        font_size=9.5,
    )
    add_textbox(
        s6,
        3.25,
        1.13,
        3.15,
        0.30,
        "Payload JSON 261 B Terbaca Jelas",
        font_size=9.5,
        bold=True,
        color=ALARM_TEXT,
        align=PP_ALIGN.RIGHT,
    )
    add_image_fit(
        s6,
        "asset screnshoot/plaintext.jpg",
        0.58,
        1.52,
        5.82,
        3.88,
        caption="Capture Wireshark port 1883: isi sensor & topik terbaca plain text",
        border=False,
    )

    # Kartu kanan: TLS 8883
    add_card(s6, 6.80, 1.02, 6.08, 4.48, fill=WHITE, border=GRAY_BORDER)
    add_badge(
        s6,
        6.97,
        1.12,
        2.75,
        0.32,
        "MQTT over TLSv1.2 (Port 8883)",
        bg_color=OK_BG,
        text_color=OK_TEXT,
        border_color=OK_TEXT,
        font_size=9.5,
    )
    add_textbox(
        s6,
        9.80,
        1.13,
        2.95,
        0.30,
        "Encrypted Application Data (288–303 B)",
        font_size=9.5,
        bold=True,
        color=OK_TEXT,
        align=PP_ALIGN.RIGHT,
    )
    add_image_fit(
        s6,
        "asset screnshoot/ciphertext TLS.jpg",
        6.93,
        1.52,
        5.82,
        3.88,
        caption="Capture Wireshark port 8883: payload terenkripsi penuh (ciphertext)",
        border=False,
    )

    # 3 KPI ringkasan bawah
    add_kpi_card(
        s6,
        0.45,
        5.66,
        4.00,
        1.25,
        "261 B → 288–303 B",
        "Perbandingan Ukuran Paket Publish",
        "Overhead TLS hanya +27 byte/pesan dibanding plain text.",
        accent=GREEN_DARK,
    )
    add_kpi_card(
        s6,
        4.66,
        5.66,
        4.00,
        1.25,
        "TLSv1.2 AES-256-GCM",
        "Suite Cipher Ternegosiasi",
        "ECDHE-RSA-AES256-GCM-SHA384 terverifikasi di log Mosquitto.",
        accent=GREEN_MID,
    )
    add_kpi_card(
        s6,
        8.88,
        5.66,
        4.00,
        1.25,
        "0 Byte Kebocoran",
        "Kerahasiaan Telemetri & Kredensial",
        "Isi JSON, kredensial, dan perintah hanya muncul sebagai Application Data.",
        accent=OK_TEXT,
    )

    set_notes(
        s6,
        "Slide ini membuktikan efektivitas enkripsi TLS secara visual lewat capture Wireshark. Pada port 1883 plain text (kiri), seluruh JSON telemetri 261 byte terbaca jelas. Pada port 8883 TLSv1.2 (kanan), data terenkripsi penuh dengan cipher ECDHE-RSA-AES256-GCM-SHA384 dan hanya menambah overhead 27 byte per publish.",
    )

    # =========================================================================
    # SLIDE 7 — UJI KEAMANAN 1B: PERBANDINGAN SERTIFIKAT ROOT_CA ASLI VS MODIFIKASI
    # =========================================================================
    s7 = setup_content_slide(
        prs,
        "Uji Keamanan 1B: Perbandingan Sertifikat ROOT_CA Asli vs Dimodifikasi",
        "KEAMANAN CA",
        7,
    )

    # Kartu Kiri: Sertifikat Asli
    add_card(s7, 0.45, 1.00, 6.08, 3.88, fill=WHITE, border=GRAY_BORDER)
    add_badge(
        s7,
        0.60,
        1.10,
        2.55,
        0.30,
        "Sertifikat ROOT_CA Asli",
        bg_color=OK_BG,
        text_color=OK_TEXT,
        border_color=OK_TEXT,
        font_size=9.2,
    )
    add_textbox(
        s7,
        3.22,
        1.11,
        3.16,
        0.28,
        "Akhir PEM: ...mFGlzO2w=",
        font_size=9.2,
        bold=True,
        color=OK_TEXT,
        align=PP_ALIGN.RIGHT,
        font_name=FONT_CODE,
    )
    add_image_fit(
        s7,
        "asset screnshoot/sertifikat_ca_asli.jpg",
        0.58,
        1.46,
        5.82,
        3.36,
        caption="Sertifikat Root CA asli (AMA-RuangServer-RootCA) pada config.h",
        border=False,
    )

    # Kartu Kanan: Sertifikat Dimodifikasi
    add_card(s7, 6.80, 1.00, 6.08, 3.88, fill=WHITE, border=GRAY_BORDER)
    add_badge(
        s7,
        6.95,
        1.10,
        2.85,
        0.30,
        "Sertifikat ROOT_CA Dimodifikasi",
        bg_color=ALARM_BG,
        text_color=ALARM_TEXT,
        border_color=ALARM_TEXT,
        font_size=9.2,
    )
    add_textbox(
        s7,
        9.82,
        1.11,
        2.92,
        0.28,
        "...mFGlzO2w=KELOMPOK4",
        font_size=9.2,
        bold=True,
        color=ALARM_TEXT,
        align=PP_ALIGN.RIGHT,
        font_name=FONT_CODE,
    )
    add_image_fit(
        s7,
        "asset screnshoot/sertifikat_ca_dimodifikasi.jpg",
        6.93,
        1.46,
        5.82,
        3.36,
        caption="Modifikasi 9 karakter ('KELOMPOK4') di baris akhir Base64 sebelum END CERTIFICATE",
        border=False,
    )

    # Tabel Perbandingan Bawah
    add_styled_table(
        s7,
        0.45,
        5.00,
        12.43,
        1.94,
        ["Aspek Pembandingan", "Sertifikat ROOT_CA Asli", "Sertifikat ROOT_CA Dimodifikasi"],
        [
            [
                "Akhir Baris Base64 PEM",
                "...mFGlzO2w= (valid sesuai ca.crt broker)",
                "...mFGlzO2w=KELOMPOK4 (ditambah 9 karakter tidak sah)",
            ],
            [
                "Validasi X.509 di ESP32",
                "Rantai sertifikat cocok dengan server.crt broker",
                "Gagal parsing / verifikasi rantai sertifikat CA",
            ],
            [
                "Status Koneksi TLS :8883",
                "STATE MQTT online (telemetri terenkripsi mengalir)",
                "MQTT failed code=-2 (handshake TLS ditolak)",
            ],
            [
                "Dampak Keamanan",
                "Enkripsi TLSv1.2 aktif tanpa setInsecure()",
                "0 data bocor ke broker / CA tidak tepercaya",
            ],
        ],
        [2.75, 4.84, 4.84],
        font_size=8.6,
    )

    set_notes(
        s7,
        "Slide ini membandingkan langsung isi blok PEM ROOT_CA asli dan versi yang dimodifikasi. Pada baris terakhir Base64 tepat sebelum -----END CERTIFICATE-----, sertifikat asli berakhir dengan mFGlzO2w=, sedangkan sertifikat uji dimodifikasi dengan tambahan KELOMPOK4 sehingga validasi X.509 pada ESP32 menolak koneksi.",
    )

    # =========================================================================
    # SLIDE 8 — UJI KEAMANAN 1C: RESPONS ESP32 (CA DIMODIFIKASI VS CA ASLI)
    # =========================================================================
    s8_ca = setup_content_slide(
        prs,
        "Uji Keamanan 1C: Respons ESP32 (CA Dimodifikasi vs CA Asli)",
        "KEAMANAN CA",
        8,
    )

    # Kiri: Saat Menggunakan CA Dimodifikasi
    add_card(s8_ca, 0.45, 1.02, 6.08, 4.94, fill=WHITE, border=GRAY_BORDER)
    add_badge(
        s8_ca,
        0.62,
        1.14,
        3.35,
        0.34,
        "Saat Menggunakan CA Dimodifikasi",
        bg_color=ALARM_BG,
        text_color=ALARM_TEXT,
        border_color=ALARM_TEXT,
        font_size=9.5,
    )
    add_textbox(
        s8_ca,
        4.05,
        1.16,
        2.32,
        0.30,
        "MQTT failed code=-2",
        font_size=9.5,
        bold=True,
        color=ALARM_TEXT,
        align=PP_ALIGN.RIGHT,
    )
    add_textbox(
        s8_ca,
        0.62,
        1.54,
        5.74,
        0.62,
        "Karena firmware tidak memakai setInsecure(), verifikasi sertifikat pada WiFiClientSecure langsung memutus handshake TLS secara berulang dan mencegah kebocoran data.",
        font_size=9.1,
        color=GRAY_DARK,
    )
    add_image_fit(
        s8_ca,
        "asset screnshoot/serial monitor menampilan MQTT Failed Code karena kunci enkripsi di ubah.jpg",
        0.62,
        2.22,
        5.74,
        3.62,
        caption="Serial Monitor: koneksi TLS :8883 ditolak berulang (code=-2)",
        border=True,
    )

    # Kanan: Saat CA Asli Dikembalikan
    add_card(s8_ca, 6.80, 1.02, 6.08, 4.94, fill=WHITE, border=GRAY_BORDER)
    add_badge(
        s8_ca,
        6.97,
        1.14,
        3.15,
        0.34,
        "Saat CA Asli Dikembalikan",
        bg_color=OK_BG,
        text_color=OK_TEXT,
        border_color=OK_TEXT,
        font_size=9.5,
    )
    add_textbox(
        s8_ca,
        10.20,
        1.16,
        2.50,
        0.30,
        "STATE MQTT online (:8883)",
        font_size=9.5,
        bold=True,
        color=OK_TEXT,
        align=PP_ALIGN.RIGHT,
    )
    add_textbox(
        s8_ca,
        6.97,
        1.54,
        5.74,
        0.62,
        "Setelah ROOT_CA asli dikembalikan ke config.h dan di-flash ulang, verifikasi rantai sertifikat berhasil serta pengiriman telemetri terenkripsi langsung pulih normal.",
        font_size=9.1,
        color=GRAY_DARK,
    )
    add_image_fit(
        s8_ca,
        "asset screnshoot/terhubung lagi setelah kunci enkripsi dikembalikan.jpg",
        6.97,
        2.22,
        5.74,
        3.62,
        caption="Serial Monitor: handshake berhasil & telemetri kembali normal",
        border=True,
    )

    add_card(s8_ca, 0.45, 6.10, 12.43, 0.82, fill=GREEN_LIGHT, border=GREEN_BORDER)
    add_textbox(
        s8_ca,
        0.65,
        6.18,
        12.0,
        0.66,
        "Kesimpulan Uji CA Invalid (LULUS): Perbandingan kedua kondisi membuktikan ESP32 memvalidasi identitas broker secara ketat lewat ROOT_CA tanpa setInsecure()—menolak CA palsu/korup (0 byte bocor) dan langsung terhubung dengan CA asli.",
        font_size=10.1,
        bold=True,
        color=GREEN_DARK,
        valign=MSO_ANCHOR.MIDDLE,
    )

    set_notes(
        s8_ca,
        "Slide ini memperlihatkan perbedaan respons langsung pada Serial Monitor ESP32. Saat memakai CA yang dimodifikasi, koneksi selalu ditolak dengan kode -2 pada fase handshake TLS. Begitu CA asli dikembalikan, node langsung berstatus online di port 8883 dan melanjutkan telemetri.",
    )

    # =========================================================================
    # SLIDE 9 — UJI KEAMANAN 2: AUTENTIKASI & TOPIC ACL (UJI #6)
    # =========================================================================
    s8 = setup_content_slide(
        prs, "Uji Keamanan 2: Autentikasi Kredensial & Topic ACL", "AUTH & ACL", 9
    )

    add_styled_table(
        s8,
        0.45,
        1.02,
        6.20,
        2.05,
        ["Akun Mosquitto", "Hak Akses Topic ACL (mosquitto_acl.txt)", "Peran"],
        [
            [
                "ama_node",
                "write .../SERVER01/{telemetry,status,ack} | read .../command",
                "Node ESP32 fisik",
            ],
            [
                "ama_operator",
                "readwrite pens/ama/#",
                "Dashboard, Monitor & Penguji",
            ],
            [
                "guest_user",
                "read pens/ama/public/# (diblokir di SERVER01)",
                "Uji pelanggaran ACL",
            ],
        ],
        [1.35, 3.25, 1.60],
        font_size=8.6,
    )

    add_styled_table(
        s8,
        0.45,
        3.22,
        6.20,
        3.68,
        ["Skenario test_security_suite.py", "Hasil Aktual", "Status"],
        [
            [
                "1. TLS Valid + ACL Sah (ama_node → /telemetry)",
                "Published, delivered_to_operator=True",
                "PASS",
            ],
            [
                "2. TLS CA Invalid (ca_invalid.crt)",
                "SSLError: CERTIFICATE_VERIFY_FAILED",
                "PASS",
            ],
            [
                "3. Autentikasi Salah (password keliru)",
                "Ditolak broker (CONNACK Not authorized)",
                "PASS",
            ],
            [
                "4. Topic ACL: guest_user → /telemetry",
                "Ditolak broker, delivered=False",
                "PASS",
            ],
            [
                "5. Topic ACL: ama_node → /command (injeksi)",
                "Denied PUBLISH rc=135, delivered=False",
                "PASS",
            ],
        ],
        [2.75, 2.65, 0.80],
        font_size=8.6,
        center_cols=(2,),
    )

    add_image_fit(
        s8,
        "asset screnshoot/uji auth + topic ACL.jpg",
        6.85,
        1.02,
        6.03,
        3.48,
        caption="Eksekusi test_security_suite.py: 5/5 skenario keamanan LULUS",
        border=True,
    )
    add_image_fit(
        s8,
        "asset screnshoot/menyalakan broker mosquitto.jpg",
        6.85,
        4.64,
        6.03,
        2.26,
        caption="Log Broker Mosquitto 2.1.2: TLSv1.2 port 8883 & penegakan ACL aktif",
        border=True,
    )

    set_notes(
        s8,
        "Selain enkripsi TLS, broker Mosquitto dikonfigurasi dengan allow_anonymous false, file password terenkripsi passwd.txt, dan aturan Topic ACL. Pengujian otomatis 5 skenario pada test_security_suite.py semuanya PASS: akun tamu tidak bisa menulis ke telemetry, dan node sensor tidak bisa menginjeksi pesan ke topik command.",
    )

    # =========================================================================
    # SLIDE 10 — AKUISISI END-TO-END, KENDALI DUA ARAH & DASHBOARD (UJI #1 & #2)
    # =========================================================================
    s9 = setup_content_slide(
        prs, "Akuisisi End-to-End, Kendali Dua Arah & Live Dashboard", "UJI #1 & #2", 10
    )

    kpis_s9 = [
        ("186 Sampel", "Baseline TLS Valid", "seq 285–470 (hw_tls_baseline.csv), rate 0,999 msg/s.", GREEN_DARK),
        ("0 Gap", "Kontinuitas Urutan", "Tidak ada paket hilang atau rusak sepanjang uji baseline.", OK_TEXT),
        ("15–45 °C", "Respons Sensor & LED", "Potensiometer penuh, push button door=1 (26×), led=1 (81×).", GREEN_MID),
        ("177,38 ms", "ACK RTT Rata-Rata", "Uji dekat (n=10, jitter 105,40 ms); kendali LED/INTERVAL/PING real-time.", GREEN_DARK),
    ]
    for idx, (val, lbl, sub, acc) in enumerate(kpis_s9):
        add_kpi_card(s9, 0.45 + idx * 3.15, 1.02, 2.98, 1.24, val, lbl, sub, accent=acc)

    add_image_fit(
        s9,
        "asset screnshoot/tampilan daashboard LIVE.jpg",
        0.45,
        2.42,
        6.10,
        4.48,
        caption="Live Web Dashboard: grafik real-time suhu, status pintu/LED, RSSI, free heap, & kontrol cepat",
        border=True,
    )
    add_image_fit(
        s9,
        "LAPORAN_BUKTI/04_screenshots/18_dashboard_ack_table.jpg",
        6.78,
        2.42,
        6.10,
        4.48,
        caption="Riwayat kendali dua arah (LED=1/0/AUTO, INTERVAL=1000, PING) beserta tabel ACK RTT",
        border=True,
    )

    set_notes(
        s9,
        "Pengujian nomor 1 dan 2 memvalidasi jalur end-to-end dari sensor fisik hingga dashboard web serta kendali dua arah. Pada baseline TLS tercatat 186 sampel valid tanpa sequence gap dengan rentang suhu 15 sampai 45 derajat Celsius, serta ACK RTT rata-rata 177,38 ms pada jarak dekat.",
    )

    # =========================================================================
    # SLIDE 11 — UJI PACKET INTEGRITY / DETEKSI ANOMALI PAKET (UJI #3)
    # =========================================================================
    s10 = setup_content_slide(
        prs, "Uji Packet Integrity: Klasifikasi Anomali Paket (7/7 LULUS)", "UJI #3", 11
    )

    add_styled_table(
        s10,
        0.45,
        1.02,
        5.85,
        4.75,
        ["No", "Skenario Injeksi Anomali", "Event Tercatat di CSV", "Status"],
        [
            ["1", "Normal berurutan (seq=1, seq=2)", "telemetry", "PASS"],
            ["2", "Paket duplikat (seq=2 ulang)", "duplicate_seq:2", "PASS"],
            ["3", "Lompatan urutan (seq 2 → 5)", "sequence_gap:2->5", "PASS"],
            ["4", "Urut terbalik (seq 5 → 3)", "out_of_order:5->3", "PASS"],
            ["5", "JSON tidak valid / terpotong", "malformed_json", "PASS"],
            ["6", "Nilai di luar rentang (temp=99.5 °C)", "schema_error:temp_c_out_of_range:99.5", "PASS"],
            ["7", "Reboot valid (boot_count=2, seq=1)", "telemetry:reboot", "PASS"],
        ],
        [0.45, 2.35, 2.35, 0.70],
        font_size=8.6,
        center_cols=(0, 3),
    )

    add_card(s10, 0.45, 5.90, 5.85, 1.00, fill=GREEN_LIGHT, border=GREEN_BORDER)
    add_textbox(
        s10,
        0.60,
        5.96,
        5.55,
        0.88,
        "Hasil: 7/7 skenario terdeteksi dan terklasifikasi terpisah pada packet_integrity_test.csv tanpa menghentikan proses monitor (0 crash). Memenuhi DEF-03 yang telah diperbaiki.",
        font_size=9.2,
        bold=True,
        color=GREEN_DARK,
        valign=MSO_ANCHOR.MIDDLE,
    )

    add_image_fit(
        s10,
        "asset screnshoot/8187b181-d66b-44fd-b440-91638e3a8dbf.jpg",
        6.50,
        1.02,
        6.38,
        3.05,
        caption="Eksekusi test_packet_integrity.py (7/7 PASS) paralel dengan log broker Mosquitto",
        border=True,
    )
    add_image_fit(
        s10,
        "test_results/integrity_check_telemetry.png",
        6.50,
        4.18,
        6.38,
        2.72,
        caption="Visualisasi hasil analisis log uji packet integrity (analyze_results.py)",
        border=True,
    )

    set_notes(
        s10,
        "Pada pengujian nomor 3, receiver diuji dengan 7 kasus anomali paket secara terarah melalui port TLS 8883. Monitor berhasil membedakan paket normal, duplikat, sequence gap, out-of-order, malformed JSON, pelanggaran rentang skema, hingga deteksi reboot valid dengan skor 7 dari 7 PASS.",
    )

    # =========================================================================
    # SLIDE 12 — KINERJA JARINGAN A: VARIASI JARAK & PENGHALANG (UJI #4)
    # =========================================================================
    s11 = setup_content_slide(
        prs, "Kinerja Jaringan A: Pengaruh Jarak & Penghalang terhadap QoS", "UJI #4 (JARAK)", 12
    )

    add_styled_table(
        s11,
        0.45,
        1.02,
        8.25,
        2.15,
        ["Posisi Node", "Sampel", "Gap", "Rate (msg/s)", "RSSI Avg", "Free Heap", "ACK RTT / Jitter"],
        [
            ["Dekat (±1–2 m LOS)", "127", "0", "1,000", "-62,87 dBm", "170.608 B", "177,38 / 105,40 ms (n=10)"],
            ["Sedang (±5 m, 1 Dinding)", "93", "0", "0,999", "-77,65 dBm", "164.774 B", "3312,19 / 3859,33 ms (n=7)"],
            ["Jauh (±10 m)", "123", "0", "3,786 (burst)", "-110,18 dBm", "202.331 B", "Offline → Flush 92 pkt / 2,13 s"],
        ],
        [1.95, 0.70, 0.48, 1.05, 1.00, 0.97, 2.10],
        font_size=8.6,
        center_cols=(1, 2, 3),
    )

    add_card(s11, 8.88, 1.02, 4.00, 2.15, fill=GREEN_LIGHT, border=GREEN_BORDER)
    add_textbox(
        s11,
        9.02,
        1.10,
        3.72,
        0.26,
        "Analisis Korelasi RSSI vs Latensi",
        font_size=10.5,
        bold=True,
        color=GREEN_DARK,
    )
    add_bullets(
        s11,
        9.00,
        1.38,
        3.76,
        1.72,
        [
            ("Redaman 1 Dinding:", "RSSI turun ke -77,65 dBm sehingga ACK RTT melonjak ~18× (3,31 s) akibat retransmisi TCP/Wi-Fi."),
            ("Batas Jauh (-110,18 dBm):", "Node masuk backoff 30 s, menyimpan 92 paket ke LittleFS, lalu flush 2.130 ms dengan 0 gap."),
        ],
        font_size=8.6,
        space_after=4.0,
    )

    # 3 Grafik posisi sejajar
    dist_imgs = [
        ("test_results/hw_near_telemetry.png", "Jarak Dekat (±1–2 m LOS): RSSI -62,87 dBm, 0 gap"),
        ("test_results/hw_middle_telemetry.png", "Jarak Sedang (±5 m, 1 Dinding): RSSI -77,65 dBm, 0 gap"),
        ("test_results/hw_far_telemetry.png", "Jarak Jauh (±10 m): Burst flush 92 paket, 0 gap"),
    ]
    for idx, (ipath, icap) in enumerate(dist_imgs):
        add_image_fit(
            s11,
            ipath,
            0.45 + idx * 4.21,
            3.32,
            4.00,
            3.58,
            caption=icap,
            border=True,
        )

    set_notes(
        s11,
        "Slide ini khusus membahas hasil variasi jarak dan penghalang. Terlihat korelasi jelas antara pelemahan RSSI dengan kenaikan RTT serta jitter. Pada jarak jauh sekitar 10 meter, koneksi sempat terputus dan mekanisme LittleFS menyelamatkan 92 paket yang langsung ter-flush dalam 2,13 detik saat sinyal kembali.",
    )

    # =========================================================================
    # SLIDE 13 — KINERJA JARINGAN B: VARIASI INTERVAL SAMPLING (UJI #4)
    # =========================================================================
    s12 = setup_content_slide(
        prs, "Kinerja Jaringan B: Variasi Interval Sampling (500 / 1000 / 2000 ms)", "UJI #4 (INTERVAL)", 13
    )

    add_styled_table(
        s12,
        0.45,
        1.02,
        8.25,
        2.15,
        ["Interval Target", "Sampel Valid", "Gap / Anomali", "Rate Aktual (msg/s)", "RSSI Avg", "Free Heap Avg"],
        [
            ["500 ms (2,000 Hz)", "78", "0 / 0", "2,000 msg/s", "-53,19 dBm", "170.520 B"],
            ["1000 ms (1,000 Hz)", "72", "0 / 0", "0,998 msg/s", "-52,00 dBm", "170.532 B"],
            ["2000 ms (0,500 Hz)", "78", "0 / 0", "0,500 msg/s", "-52,28 dBm", "170.692 B"],
        ],
        [1.75, 1.15, 1.15, 1.55, 1.25, 1.40],
        font_size=9.0,
        center_cols=(1, 2, 3, 4, 5),
    )

    add_card(s12, 8.88, 1.02, 4.00, 2.15, fill=GREEN_LIGHT, border=GREEN_BORDER)
    add_textbox(
        s12,
        9.02,
        1.10,
        3.72,
        0.26,
        "Presisi Timer & Stabilitas Memori",
        font_size=10.5,
        bold=True,
        color=GREEN_DARK,
    )
    add_bullets(
        s12,
        9.00,
        1.38,
        3.76,
        1.72,
        [
            ("Throughput Presisi:", "Rate aktual tepat menyamai target teoritis (2,000 / 0,998 / 0,500 msg/s) dengan 0 loss."),
            ("Trade-off Interval 2000 ms:", "Dipilih sebagai default karena menjaga free heap tetap ~170,6 KB dan hemat bandwidth TLS tanpa kehilangan respons alarm."),
        ],
        font_size=8.6,
        space_after=4.0,
    )

    int_imgs = [
        ("test_results/hw_int500_telemetry.png", "Interval 500 ms: 78 paket, rate 2,000 msg/s"),
        ("test_results/hw_int1000_telemetry.png", "Interval 1000 ms: 72 paket, rate 0,998 msg/s"),
        ("test_results/hw_int2000_telemetry.png", "Interval 2000 ms (Default): 78 paket, rate 0,500 msg/s"),
    ]
    for idx, (ipath, icap) in enumerate(int_imgs):
        add_image_fit(
            s12,
            ipath,
            0.45 + idx * 4.21,
            3.32,
            4.00,
            3.58,
            caption=icap,
            border=True,
        )

    set_notes(
        s12,
        "Selanjutnya untuk variasi interval sampling 500, 1000, dan 2000 ms, penjadwalan non-blocking menghasilkan message rate yang sangat presisi sesuai target tanpa satu pun sequence gap, dan pemakaian free heap tetap konsisten di kisaran 170,5 KB.",
    )

    # =========================================================================
    # SLIDE 14 — UJI FAULT INJECTION & RECOVERY A: MATRIKS 4 GANGGUAN (UJI #7)
    # =========================================================================
    s13 = setup_content_slide(
        prs,
        "Uji Fault Injection & Recovery A: Matriks 4 Gangguan (5 Parameter Wajib)",
        "UJI #7 (1/2)",
        14,
    )

    add_styled_table(
        s13,
        0.45,
        1.02,
        12.43,
        4.62,
        ["Skenario Gangguan", "Waktu Mulai", "Deteksi Sistem", "Respons Sistem", "Data Terdampak", "Waktu Pemulihan"],
        [
            [
                "1. Broker Mosquitto Mati (45–60 dtk)",
                "Saat seq=414–418",
                "MQTT failed code=-2",
                "Backoff 1s→2s→4s→8s; buffering LittleFS (total_buffered=7)",
                "7 paket di-buffer (flush 0 remaining)",
                "recovery_ms=64.834 ms; flush 17 ms",
            ],
            [
                "2. AP / Hotspot Wi-Fi Mati (11.31–11.32)",
                "11:31 WIB (seq=594)",
                "STATE Wi-Fi lost",
                "Backoff Wi-Fi 1s→2s→4s→8s→30s; simpan ke LittleFS",
                "Buffered 7+ paket (uji jauh: 92 paket)",
                "Wi-Fi & MQTT online otomatis (remaining=0)",
            ],
            [
                "3. Cabut Daya ESP32 (11.35–11.36)",
                "11:35 WIB (set INTERVAL=1000)",
                "Broker deteksi keep-alive > 30 s → Last Will offline",
                "Boot ulang: boot_count 32→33, NVS interval=1000 ms bertahan, buffer seq 1–2",
                "2 paket saat reconnect awal",
                "Online segera; flushed count=2 dalam 59 ms",
            ],
            [
                "4. Sertifikat CA Invalid (KELOMPOK4)",
                "Saat upload config.h dengan ROOT_CA rusak",
                "MQTT failed code=-2 (TLS handshake ditolak WiFiClientSecure)",
                "Koneksi ke broker tidak sah diblokir; backoff aktif & sampel tetap disimpan lokal ke LittleFS (seq=6–13)",
                "0 paket bocor ke broker tidak sah; sampel aman di buffer lokal",
                "Online kembali otomatis segera setelah ROOT_CA valid dikembalikan",
            ],
        ],
        [2.05, 1.35, 1.95, 2.75, 2.13, 2.20],
        font_size=8.6,
    )

    # Baris catatan defect Before-After
    add_card(s13, 0.45, 5.78, 12.43, 1.12, fill=GREEN_LIGHT, border=GREEN_BORDER)
    add_textbox(
        s13,
        0.62,
        5.84,
        12.08,
        1.00,
        "Catatan Defect (Before–After): 4 defect tahap simulasi (DEF-01 partisi LittleFS, DEF-02 spam log VFS, DEF-03 klasifikasi parser, DEF-04 backoff sim) berstatus CLOSED. Pada uji hardware mendadak (hw_fault_injection.csv) tercatat 3 celah awal (seq 415, 535–549, 585–593) akibat kondisi TCP half-open pada MQTT QoS 0 sebelum socket mendeteksi putus; begitu offline terdeteksi, LittleFS menjamin 0 data hilang (flush 100% utuh).",
        font_size=9.1,
        color=GREEN_DARK,
        valign=MSO_ANCHOR.MIDDLE,
    )

    set_notes(
        s13,
        "Slide 14 menyajikan matriks lengkap 4 skenario uji fault injection sesuai persyaratan minimal 4 gangguan dengan 5 parameter wajib: broker Mosquitto mati, AP Wi-Fi mati, cabut daya ESP32 dengan verifikasi Last Will serta NVS, dan sertifikat CA invalid (KELOMPOK4).",
    )

    # =========================================================================
    # SLIDE 15 — UJI FAULT INJECTION & RECOVERY B: BUKTI SCREENSHOT 4 GANGGUAN
    # =========================================================================
    s13b = setup_content_slide(
        prs,
        "Uji Fault Injection & Recovery B: Bukti Screenshot 4 Gangguan",
        "UJI #7 (2/2)",
        15,
    )

    fi_quads = [
        (
            "FI-1: Broker Mati (45–60 dtk)",
            "recovery_ms=64.834 | flush 7 pkt",
            "asset screnshoot/uji broker dimatikan.jpg",
            "Broker mati → backoff & LittleFS buffer",
            "asset screnshoot/broker dinyalakan kembali.jpg",
            "Broker nyala → pulih & flush otomatis",
        ),
        (
            "FI-2: AP / Wi-Fi Mati (60 dtk)",
            "STATE Wi-Fi lost → 0 loss",
            "asset screnshoot/pengujian AP dimatikan.jpg",
            "AP dimatikan → backoff Wi-Fi aktif",
            "asset screnshoot/AP dihidupkan lagi.jpg",
            "AP hidup → Wi-Fi & MQTT online lagi",
        ),
        (
            "FI-3: Cabut Daya & Last Will",
            "boot 32→33 | NVS 1000 ms utuh",
            "LAPORAN_BUKTI/04_screenshots/14_fault3_cabut_daya_interval.jpg",
            "Set INTERVAL=1000 (RTT 276,45 ms)",
            "LAPORAN_BUKTI/04_screenshots/15_fault3_cabut_daya_reboot_lwt.jpg",
            "Last Will offline, reboot seq=1 & flush",
        ),
        (
            "FI-4: Sertifikat CA Invalid",
            "code=-2 | 0 bocor | buffer seq 6–13",
            "asset screnshoot/serial monitor menampilan MQTT Failed Code karena kunci enkripsi di ubah.jpg",
            "CA dirusak → handshake ditolak (code=-2)",
            "asset screnshoot/terhubung lagi setelah kunci enkripsi dikembalikan.jpg",
            "CA valid kembali → online & flush aman",
        ),
    ]
    for q_idx, (qtitle, qbadge, img1, cap1, img2, cap2) in enumerate(fi_quads):
        col = q_idx % 2
        row = q_idx // 2
        qx = 0.45 + col * 6.33
        qy = 1.00 + row * 3.02
        add_card(s13b, qx, qy, 6.10, 2.88, fill=WHITE, border=GRAY_BORDER)
        add_badge(
            s13b,
            qx + 0.12,
            qy + 0.08,
            2.95,
            0.28,
            qtitle,
            bg_color=GREEN_DARK,
            text_color=WHITE,
            font_size=9.0,
        )
        add_textbox(
            s13b,
            qx + 3.12,
            qy + 0.08,
            2.86,
            0.28,
            qbadge,
            font_size=8.6,
            bold=True,
            color=GREEN_MID,
            align=PP_ALIGN.RIGHT,
            valign=MSO_ANCHOR.MIDDLE,
        )
        add_image_fit(
            s13b,
            img1,
            qx + 0.12,
            qy + 0.42,
            2.88,
            2.38,
            caption=cap1,
            border=True,
        )
        add_image_fit(
            s13b,
            img2,
            qx + 3.10,
            qy + 0.42,
            2.88,
            2.38,
            caption=cap2,
            border=True,
        )

    set_notes(
        s13b,
        "Slide 15 melampirkan bukti visual before-after dari keempat gangguan uji fault injection: FI-1 broker dimatikan & dinyalakan kembali, FI-2 AP Wi-Fi dimatikan & dihidupkan lagi, FI-3 cabut daya dengan Last Will offline serta NVS interval bertahan, dan FI-4 penolakan CA invalid serta pemulihannya.",
    )

    # =========================================================================
    # SLIDE 16 — WEB OTA UPDATE TERAUTENTIKASI (UJI #8)
    # =========================================================================
    s14 = setup_content_slide(
        prs, "Pemeliharaan Nirkabel: Web OTA Update Terautentikasi", "UJI #8 (WEB OTA)", 16
    )

    ota_cols = [
        (
            "Uji Negatif 1: Tanpa Login",
            "HTTP 401 Unauthorized",
            ALARM_TEXT,
            ALARM_BG,
            "Akses ke http://172.20.10.2/ tanpa kredensial atau menekan Cancel langsung ditolak dengan HTTP 401 Unauthorized.",
            "LAPORAN_BUKTI/04_screenshots/03_ota_login_prompt.png",
            "Prompt HTTP Basic Auth Web OTA pada browser",
        ),
        (
            "Uji Negatif 2: File Non-.bin",
            "UPDATE FAILED (Node Aman)",
            WARN_TEXT,
            WARN_BG,
            "Mengunggah file acak selain binary ESP32 ditolak mekanisme Update.end() dengan pesan UPDATE FAILED; firmware lama tetap berjalan normal.",
            "asset screnshoot/update failed (menambahkan file random).jpg",
            "Penolakan file invalid pada halaman Web OTA",
        ),
        (
            "Uji Positif: Binary 1.0.1-tls",
            "UPDATE OK & Reboot Mandiri",
            OK_TEXT,
            OK_BG,
            "Mengunggah .bin versi 1.0.1-tls berhasil (UPDATE OK; ESP32 akan restart). Tercatat 656 telemetri stabil di hw_ota_test.csv (heap 169.216 B).",
            "asset screnshoot/menambahkan firmware yang sesuai.jpg",
            "Upload firmware .bin valid & migrasi ke versi 1.0.1-tls",
        ),
    ]
    for idx, (otitle, obadge, ocol, obg, odesc, oimg, ocap) in enumerate(ota_cols):
        ox = 0.45 + idx * 4.21
        add_card(s14, ox, 1.02, 4.00, 5.88, fill=WHITE, border=GRAY_BORDER)
        add_rect(s14, ox, 1.02, 4.00, 0.08, fill=ocol, border=None)
        add_textbox(
            s14,
            ox + 0.14,
            1.16,
            3.72,
            0.30,
            otitle,
            font_size=11.5,
            bold=True,
            color=GRAY_DARK,
        )
        add_badge(
            s14,
            ox + 0.14,
            1.50,
            3.72,
            0.32,
            obadge,
            bg_color=obg,
            text_color=ocol,
            border_color=ocol,
            font_size=9.2,
        )
        add_textbox(
            s14,
            ox + 0.14,
            1.90,
            3.72,
            0.98,
            odesc,
            font_size=9.0,
            color=GRAY_DARK,
        )
        add_image_fit(
            s14,
            oimg,
            ox + 0.14,
            2.96,
            3.72,
            3.80,
            caption=ocap,
            border=True,
        )

    set_notes(
        s14,
        "Pemeliharaan firmware nirkabel dilakukan via Web OTA pada partisi dual-OTA Minimal SPIFFS. Ketiga skenario—penolakan akses tanpa login (401), penolakan file non-binary (UPDATE FAILED), dan pembaruan sukses ke versi 1.0.1-tls—berjalan sesuai spesifikasi.",
    )

    # =========================================================================
    # SLIDE 17 — INTEGRATION TEST KONTINU 30 MENIT (UJI #9)
    # =========================================================================
    s15 = setup_content_slide(
        prs, "Integration Test End-to-End Kontinu 30 Menit", "UJI #9 (30 MENIT)", 17
    )

    kpis_s15 = [
        ("30,68 Menit", "Durasi Kontinu", "1.840,8 detik nonstop (boot_count=34).", GREEN_DARK),
        ("2.250 Paket", "Telemetri Valid", "seq 1583–3832 + 188 status + 32 ACK.", GREEN_MID),
        ("0 Anomali", "Gap / Dup / Schema", "0 gap, 0 duplikat, 0 malformed, 0 schema err.", OK_TEXT),
        ("170.012 B", "Free Heap Rata-Rata", "Awal 170.692 B → Akhir 170.324 B (0 memory leak).", GREEN_DARK),
        ("-41,79 dBm", "RSSI Rata-Rata", "Message rate stabil 1,207 msg/s.", GREEN_MID),
        ("546,94 ms", "ACK RTT Mean (n=31)", "Min 45,57 ms, jitter 552,17 ms.", GREEN_DARK),
    ]
    for idx, (val, lbl, sub, acc) in enumerate(kpis_s15):
        col = idx % 2
        row = idx // 2
        add_kpi_card(
            s15,
            0.45 + col * 2.58,
            1.02 + row * 1.12,
            2.46,
            1.03,
            val,
            lbl,
            sub,
            accent=acc,
        )

    add_image_fit(
        s15,
        "asset screnshoot/uji TLS di wireshark pada kondisi warning (terenkripsi).jpg",
        0.45,
        4.42,
        5.04,
        2.48,
        caption="Dashboard + Wireshark TLS (:8883) paralel saat kondisi WARN/ALARM",
        border=True,
    )

    add_image_fit(
        s15,
        "test_results/hw_30min_telemetry.png",
        5.68,
        1.02,
        7.20,
        3.82,
        caption="Grafik Integration Test 30,68 Menit (dashboard_log.csv): suhu, RSSI, dan free_heap stabil",
        border=True,
    )
    add_image_fit(
        s15,
        "asset screnshoot/uji TLS di wireshark pada kondisi sensor aman (terenkripsi).jpg",
        5.68,
        4.96,
        7.20,
        1.94,
        caption="Verifikasi paralel kondisi OK pada dashboard & trafik TLS terenkripsi di Wireshark",
        border=True,
    )

    set_notes(
        s15,
        "Pada uji integrasi kontinu selama 30,68 menit, sistem memproses 2.250 paket telemetri valid tanpa satu pun sequence gap, duplikat, atau error skema. Free heap pada awal dan akhir pengujian tetap berada di sekitar 170 KB sehingga dipastikan tidak ada memory leak.",
    )

    # =========================================================================
    # SLIDE 18 — UJI REPEATABILITY OLEH PENGUJI INDEPENDEN (UJI #10)
    # =========================================================================
    s16 = setup_content_slide(
        prs, "Uji Repeatability oleh Penguji Independen (hw_repeat.csv)", "UJI #10 (REPEAT)", 18
    )

    add_card(s16, 0.45, 1.02, 6.40, 1.48, fill=GREEN_LIGHT, border=GREEN_BORDER)
    add_textbox(
        s16,
        0.60,
        1.10,
        6.10,
        0.28,
        "Prosedur Pengujian Ulang (Penguji Kedua — Laptop Terpisah)",
        font_size=11.0,
        bold=True,
        color=GREEN_DARK,
    )
    add_textbox(
        s16,
        0.60,
        1.40,
        6.10,
        1.02,
        "Rekan penguji dari laptop berbeda (IP 172.20.10.3) mengikuti panduan proyek untuk terhubung ke broker TLS (172.20.10.4:8883) dengan ca.crt & akun ama_operator, merekam 167 paket ke hw_repeat.csv (5,54 menit), serta menguji perintah dua arah LED=1, LED=0, LED=AUTO, dan PING.",
        font_size=9.2,
        color=GRAY_DARK,
    )

    add_styled_table(
        s16,
        0.45,
        2.64,
        6.40,
        4.26,
        ["Metrik Repeatability", "Penguji Awal (Baseline/30m)", "Penguji Ulang (hw_repeat)", "Konsistensi"],
        [
            ["Sampel & Durasi", "78 pkt (int2000) / 2.250 (30m)", "167 telemetri (seq 1199–1365, 5,54m)", "Stabil & lengkap"],
            ["Gap / Dup / Error", "0 / 0 / 0", "0 / 0 / 0", "100% Identik"],
            ["Message Rate (2000 ms)", "0,500 msg/s (hw_int2000)", "0,500 msg/s", "Selisih 0%"],
            ["Free Heap Rata-Rata", "170.012 – 170.692 B", "170.252 B", "Selisih < 0,3%"],
            ["ACK RTT Mean (ms)", "546,94 ms (n=31, 30m)", "537,15 ms (n=7, min 213,13)", "Selisih ~1,8%"],
            ["Kendali & Status", "OK / ALARM, LED=1/0/AUTO", "140 OK, 27 ALARM, 7 ACK", "LULUS"],
        ],
        [1.55, 1.75, 1.95, 1.15],
        font_size=8.4,
        center_cols=(3,),
    )

    rep_imgs = [
        ("asset screnshoot/ip laptop penguji.jpeg", "1. IP Laptop Penguji: 172.20.10.3"),
        ("asset screnshoot/laptop penguji berhasil terhubung ke broker.jpeg", "2. Terhubung TLS :8883 → hw_repeat.csv"),
        ("asset screnshoot/penguji test SERVER01 LED=1.jpeg", "3. Uji Perintah LED=1 → ACK OK"),
        ("asset screnshoot/penguji test SERVER01 LED=0.jpeg", "4. Uji Perintah LED=0 → ACK OK"),
        ("asset screnshoot/penguji test SERVER01 PING.jpeg", "5. Uji Perintah PING → ACK PONG"),
        ("asset screnshoot/penguji test SERVER01 LED=AUTO.jpeg", "6. Uji Perintah LED=AUTO → ACK OK"),
    ]
    for idx, (ipath, icap) in enumerate(rep_imgs):
        col = idx % 2
        row = idx // 2
        add_image_fit(
            s16,
            ipath,
            7.02 + col * 2.98,
            1.02 + row * 1.99,
            2.88,
            1.90,
            caption=icap,
            border=True,
        )

    set_notes(
        s16,
        "Slide ini menampilkan penambahan hasil uji repeatability dari laptop penguji independen (172.20.10.3). Selama 5,54 menit terkumpul 167 telemetri dengan 0 gap, message rate tepat 0,500 msg/s (selisih 0% dibanding penguji awal), free heap 170.252 byte, serta rata-rata ACK RTT 537,15 ms untuk 7 perintah dua arah.",
    )

    # =========================================================================
    # SLIDE 19 — PERTAHANAN KEPUTUSAN DESAIN BERBASIS BUKTI (POIN 9)
    # =========================================================================
    s17 = setup_content_slide(
        prs, "Pertahanan Keputusan Desain Berbasis Bukti (Poin 9)", "DESIGN DEFENSE", 19
    )

    add_styled_table(
        s17,
        0.45,
        1.02,
        12.43,
        5.88,
        ["Elemen Desain", "Keputusan Terpilih", "Pembanding", "Bukti Kuantitatif Lapangan (Lulus Uji)"],
        [
            [
                "1. Format Data",
                "JSON Terstruktur (12 field, ~185–240 B)",
                "CSV / Framed text",
                "Self-describing; Schema error = 0 pada 2.250+ paket uji 30m & deteksi 7/7 anomali.",
            ],
            [
                "2. Protokol",
                "MQTT over TLS (:8883) + LWT + QoS 1 cmd",
                "MQTT Plain (:1883) & HTTP polling",
                "Koneksi persisten tanpa polling; overhead TLS hanya +27 byte/publish (261 B → 288 B); ACK RTT dekat 177,38 ms.",
            ],
            [
                "3. Interval",
                "Default 2000 ms (dinamis 500–60000 ms + NVS)",
                "Interval tetap 500 ms / 1000 ms",
                "Rate presisi 2,000 / 0,998 / 0,500 msg/s (0 gap); 2000 ms hemat bandwidth; bertahan setelah reboot via NVS.",
            ],
            [
                "4. Topologi",
                "Star (ESP32 STA → AP 2,4 GHz → Broker)",
                "Variasi jarak dekat/sedang/jauh",
                "Broker terpusat memudahkan ACL; stabil hingga -77,65 dBm & tetap pulih dari -110,18 dBm.",
            ],
            [
                "5. Mekanisme Retry",
                "Non-blocking millis() + Exponential Backoff 1–30 s",
                "Blocking while(!connect) / retry tetap",
                "Terbukti di uji broker mati (64,8 s), AP mati, dan jarak jauh (30 s) tanpa membuat MCU hang.",
            ],
            [
                "6. Buffer Offline",
                "Store-and-Forward LittleFS (/telemetry.log, 64 KB)",
                "Tanpa buffer (drop saat offline)",
                "Menampung hingga 92 paket saat offline di jarak jauh & flush 2.130 ms dengan 0 sequence gap.",
            ],
            [
                "7. Keamanan & OTA",
                "TLS ROOT_CA + passwd + ACL + Web OTA Basic Auth",
                "Plain / setInsecure() / flash kabel",
                "5/5 skenario auth/ACL PASS, CA invalid ditolak code=-2, dan OTA 1.0.0-tls → 1.0.1-tls sukses nirkabel.",
            ],
        ],
        [1.75, 3.00, 2.35, 5.33],
        font_size=8.7,
    )

    set_notes(
        s17,
        "Slide ini mempertahankan tujuh keputusan desain utama proyek berdasarkan bukti kuantitatif hasil pengujian—mulai dari format JSON 12 field, protokol MQTT TLS dengan overhead hanya 27 byte, interval dinamis 2000 ms, hingga mekanisme backoff dan LittleFS.",
    )

    # =========================================================================
    # SLIDE 20 — REKAPITULASI 10/10 PENGUJIAN, EVALUASI & PENUTUP
    # =========================================================================
    s18 = setup_content_slide(
        prs, "Rekapitulasi 10/10 Pengujian, Evaluasi & Kesimpulan", "PENUTUP", 20
    )

    add_styled_table(
        s18,
        0.45,
        1.02,
        7.35,
        5.88,
        ["No", "Butir Pengujian Proyek", "Ringkasan Bukti Aktual", "Status"],
        [
            ["1", "Akuisisi End-to-End", "186 sampel baseline (15–45 °C, door, LED), 0 gap", "LULUS"],
            ["2", "Kendali Dua Arah & ACK", "LED/INTERVAL/PING real-time; RTT 177,38 ms (dekat)", "LULUS"],
            ["3", "Packet Integrity", "7/7 anomali terklasifikasi terpisah (0 crash)", "LULUS"],
            ["4", "Kinerja Jarak & Interval", "Rate 2,000/0,998/0,500 msg/s; flush 92 pkt di ±10 m", "LULUS"],
            ["5", "Enkripsi TLS & CA Invalid", "+27 B TLSv1.2; CA modifikasi ditolak code=-2", "LULUS"],
            ["6", "Autentikasi & Topic ACL", "5/5 skenario test_security_suite.py PASS", "LULUS"],
            ["7", "Fault Injection & Recovery", "4 gangguan (broker, AP, daya, CA invalid) pulih & NVS utuh", "LULUS"],
            ["8", "Web OTA Update", "401 unauth, non-.bin failed, 1.0.1-tls sukses", "LULUS"],
            ["9", "Integration Test 30 Menit", "30,68 mnt, 2.250 pkt, 0 gap, heap 170 KB stabil", "LULUS"],
            ["10", "Repeatability (Penguji Lain)", "hw_repeat.csv 167 pkt, rate 0,500 msg/s, 7 ACK", "LULUS"],
        ],
        [0.42, 2.25, 3.83, 0.85],
        font_size=8.4,
        center_cols=(0, 3),
    )

    # Panel kanan hijau tua: Kesimpulan & Saran
    add_card(s18, 8.02, 1.02, 4.86, 5.88, fill=GREEN_DARK, border=GREEN_DARK)
    add_badge(
        s18,
        8.24,
        1.20,
        2.35,
        0.34,
        "10 / 10 PENGUJIAN LULUS",
        bg_color=OK_BG,
        text_color=OK_TEXT,
        font_size=9.5,
    )

    add_textbox(
        s18,
        8.24,
        1.68,
        4.42,
        0.32,
        "Kesimpulan Utama",
        font_size=13.0,
        bold=True,
        color=WHITE,
    )
    add_textbox(
        s18,
        8.24,
        2.02,
        4.42,
        1.48,
        "Sistem monitoring ruang server berbasis ESP32 terbukti aman (TLSv1.2 + ACL), tahan gangguan jaringan dan daya (backoff + LittleFS + NVS), mudah diperbarui lewat Web OTA, stabil selama 30,68 menit tanpa memory leak, serta repeatable oleh penguji independen.",
        font_size=9.6,
        color=GREEN_LIGHT,
    )

    add_rect(s18, 8.24, 3.60, 4.42, 0.015, fill=GREEN_BORDER, border=None)
    add_textbox(
        s18,
        8.24,
        3.74,
        4.42,
        0.32,
        "Rekomendasi Pengembangan Produksi",
        font_size=12.0,
        bold=True,
        color=WHITE,
    )
    add_textbox(
        s18,
        8.24,
        4.08,
        4.42,
        1.52,
        "1. Membungkus halaman Web OTA dengan HTTPS / mTLS agar kredensial HTTP Basic Auth tidak melintas tanpa enkripsi.\n"
        "2. Menggunakan client MQTT berkemampuan publish QoS 1 (mis. esp-mqtt / AsyncMqttClient) untuk menutup celah TCP half-open pada detik awal putus broker.",
        font_size=9.3,
        color=GREEN_LIGHT,
    )

    add_card(s18, 8.24, 5.75, 4.42, 0.94, fill=GREEN_MID, border=GREEN_BORDER)
    add_textbox(
        s18,
        8.36,
        5.84,
        4.18,
        0.76,
        "Terima Kasih\nSesi Tanya Jawab & Demo Sistem",
        font_size=13.5,
        bold=True,
        color=WHITE,
        align=PP_ALIGN.CENTER,
        valign=MSO_ANCHOR.MIDDLE,
    )

    set_notes(
        s18,
        "Seluruh 10 butir pengujian proyek dinyatakan LULUS setelah dilengkapi uji repeatability pada hw_repeat.csv. Sebagai saran pengembangan ke lingkungan produksi, Web OTA sebaiknya dibungkus HTTPS dan publish telemetri ditingkatkan ke QoS 1. Terima kasih atas perhatiannya.",
    )

    prs.save(str(OUTPUT_PPTX))
    return OUTPUT_PPTX


if __name__ == "__main__":
    out = build_presentation()
    print(f"PPTX berhasil dibuat: {out} ({out.stat().st_size:,} bytes)")
