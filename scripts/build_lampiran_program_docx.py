#!/usr/bin/env python3
"""Generate dokumen .docx Lampiran Program (kode kunci & konfigurasi inti proyek ESP32 TLS)."""

from __future__ import annotations

from pathlib import Path
from typing import Sequence

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor

PROJECT_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DOCX = PROJECT_DIR / "Lampiran_Program_Proyek_ESP32_TLS.docx"

# Palet Hijau Tua – Putih – Abu Gelap (serasi dengan modul & PPT)
HEX_GREEN_DARK = "0F4C3A"
HEX_GREEN_MID = "166B52"
HEX_GREEN_LIGHT = "E8F3EF"
HEX_GREEN_BORDER = "B7D8CC"
HEX_ROW_ALT = "F0F5F3"
HEX_CODE_BG = "F3F4F6"
HEX_CODE_HDR = "E5E7EB"
HEX_BORDER = "D1D5DB"

RGB_GREEN_DARK = RGBColor(0x0F, 0x4C, 0x3A)
RGB_GREEN_MID = RGBColor(0x16, 0x6B, 0x52)
RGB_DARK = RGBColor(0x1F, 0x29, 0x37)
RGB_MID = RGBColor(0x4B, 0x55, 0x63)
RGB_WHITE = RGBColor(0xFF, 0xFF, 0xFF)


def read_lines(rel_path: str, start_line: int | None = None, end_line: int | None = None) -> str:
    path = PROJECT_DIR / rel_path
    if not path.exists():
        raise FileNotFoundError(f"File sumber tidak ditemukan: {path}")
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    if start_line is None and end_line is None:
        return "\n".join(lines).rstrip()
    s_idx = max(0, (start_line or 1) - 1)
    e_idx = min(len(lines), end_line or len(lines))
    return "\n".join(lines[s_idx:e_idx]).rstrip()


def set_cell_shading(cell, fill_hex: str) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tcPr.append(shd)


def set_cell_margins(cell, top: int = 80, bottom: int = 80, left: int = 120, right: int = 120) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for side, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def set_cell_borders(
    cell,
    top: tuple[str, str] | None = ("4", HEX_BORDER),
    bottom: tuple[str, str] | None = ("4", HEX_BORDER),
    left: tuple[str, str] | None = ("4", HEX_BORDER),
    right: tuple[str, str] | None = ("4", HEX_BORDER),
) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcBorders = OxmlElement("w:tcBorders")
    for name, spec in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        el = OxmlElement(f"w:{name}")
        if spec is None:
            el.set(qn("w:val"), "none")
        else:
            sz, color = spec
            el.set(qn("w:val"), "single")
            el.set(qn("w:sz"), sz)
            el.set(qn("w:space"), "0")
            el.set(qn("w:color"), color)
        tcBorders.append(el)
    tcPr.append(tcBorders)


def set_col_widths(table, widths_cm: Sequence[float]) -> None:
    table.autofit = False
    for row in table.rows:
        for idx, w in enumerate(widths_cm):
            row.cells[idx].width = Cm(w)


def add_field(run, field_text: str) -> None:
    fldChar1 = parse_xml(r'<w:fldChar %s w:fldCharType="begin"/>' % nsdecls("w"))
    instrText = parse_xml(r'<w:instrText %s xml:space="preserve"> %s </w:instrText>' % (nsdecls("w"), field_text))
    fldChar2 = parse_xml(r'<w:fldChar %s w:fldCharType="separate"/>' % nsdecls("w"))
    fldChar3 = parse_xml(r'<w:fldChar %s w:fldCharType="end"/>' % nsdecls("w"))
    run._r.append(fldChar1)
    run._r.append(instrText)
    run._r.append(fldChar2)
    run._r.append(fldChar3)


def add_banner(doc: Document) -> None:
    tbl = doc.add_table(rows=1, cols=2)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    c0, c1 = tbl.rows[0].cells
    set_col_widths(tbl, [4.0, 13.0])

    set_cell_shading(c0, HEX_GREEN_DARK)
    set_cell_margins(c0, top=160, bottom=160, left=160, right=140)
    set_cell_borders(c0, top=None, bottom=None, left=None, right=None)
    c0.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    p0 = c0.paragraphs[0]
    p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p0.paragraph_format.space_before = Pt(0)
    p0.paragraph_format.space_after = Pt(0)
    r0 = p0.add_run("LAMPIRAN\nPROGRAM")
    r0.font.name = "Segoe UI"
    r0.font.size = Pt(15)
    r0.font.bold = True
    r0.font.color.rgb = RGB_WHITE

    set_cell_shading(c1, HEX_GREEN_LIGHT)
    set_cell_margins(c1, top=140, bottom=140, left=180, right=160)
    set_cell_borders(
        c1,
        top=("6", HEX_GREEN_BORDER),
        bottom=("6", HEX_GREEN_BORDER),
        left=None,
        right=("6", HEX_GREEN_BORDER),
    )
    c1.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    p1 = c1.paragraphs[0]
    p1.paragraph_format.space_before = Pt(0)
    p1.paragraph_format.space_after = Pt(3)
    r1 = p1.add_run(
        "Implementasi Node Telemetri Ruang Server Terenkripsi (MQTT over TLS) "
        "dengan Topic ACL, Store-and-Forward, dan Web OTA Berbasis ESP32"
    )
    r1.font.name = "Segoe UI"
    r1.font.size = Pt(11.5)
    r1.font.bold = True
    r1.font.color.rgb = RGB_GREEN_DARK

    p2 = c1.add_paragraph()
    p2.paragraph_format.space_before = Pt(0)
    p2.paragraph_format.space_after = Pt(0)
    r2 = p2.add_run(
        "Workshop Aplikasi Mikroprosesor dan Antarmuka — Teknik Telekomunikasi PENS (Semester 7) | "
        "Node: SERVER01 | Firmware: 1.0.1-tls"
    )
    r2.font.name = "Segoe UI"
    r2.font.size = Pt(8.5)
    r2.font.color.rgb = RGB_MID

    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(4)
    sp.paragraph_format.space_after = Pt(4)


def add_section_heading(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    pPr = p._p.get_or_add_pPr()
    pBdr = parse_xml(
        f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="12" w:space="3" w:color="{HEX_GREEN_DARK}"/></w:pBdr>'
    )
    pPr.append(pBdr)
    r = p.add_run(text)
    r.font.name = "Segoe UI"
    r.font.size = Pt(13)
    r.font.bold = True
    r.font.color.rgb = RGB_GREEN_DARK


def add_sub_heading(doc: Document, title: str, desc: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(title)
    r.font.name = "Segoe UI"
    r.font.size = Pt(10.5)
    r.font.bold = True
    r.font.color.rgb = RGB_GREEN_MID

    p_desc = doc.add_paragraph()
    p_desc.paragraph_format.space_before = Pt(0)
    p_desc.paragraph_format.space_after = Pt(4)
    p_desc.paragraph_format.keep_with_next = True
    rd = p_desc.add_run(desc)
    rd.font.name = "Segoe UI"
    rd.font.size = Pt(9.2)
    rd.font.color.rgb = RGB_DARK


def add_note_box(doc: Document, text: str) -> None:
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.rows[0].cells[0]
    set_col_widths(tbl, [17.0])
    set_cell_shading(cell, HEX_GREEN_LIGHT)
    set_cell_margins(cell, top=80, bottom=80, left=140, right=120)
    set_cell_borders(
        cell,
        top=("4", HEX_GREEN_BORDER),
        bottom=("4", HEX_GREEN_BORDER),
        left=("24", HEX_GREEN_DARK),
        right=("4", HEX_GREEN_BORDER),
    )
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    r = p.add_run(text)
    r.font.name = "Segoe UI"
    r.font.size = Pt(8.8)
    r.font.color.rgb = RGB_GREEN_DARK

    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(2)
    sp.paragraph_format.space_after = Pt(4)


def add_code_block(doc: Document, label: str, code_text: str) -> None:
    tbl = doc.add_table(rows=2, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_col_widths(tbl, [17.0])

    # Header bar
    hdr = tbl.rows[0].cells[0]
    set_cell_shading(hdr, HEX_CODE_HDR)
    set_cell_margins(hdr, top=55, bottom=55, left=120, right=120)
    set_cell_borders(
        hdr,
        top=("4", HEX_BORDER),
        bottom=("4", HEX_BORDER),
        left=("24", HEX_GREEN_DARK),
        right=("4", HEX_BORDER),
    )
    trPr = tbl.rows[0]._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:cantSplit"))

    ph = hdr.paragraphs[0]
    ph.paragraph_format.space_before = Pt(0)
    ph.paragraph_format.space_after = Pt(0)
    ph.paragraph_format.keep_with_next = True
    rh = ph.add_run(label)
    rh.font.name = "Segoe UI"
    rh.font.size = Pt(8.5)
    rh.font.bold = True
    rh.font.color.rgb = RGB_GREEN_DARK

    # Code body
    body = tbl.rows[1].cells[0]
    set_cell_shading(body, HEX_CODE_BG)
    set_cell_margins(body, top=80, bottom=80, left=120, right=100)
    set_cell_borders(
        body,
        top=None,
        bottom=("4", HEX_BORDER),
        left=("24", HEX_GREEN_DARK),
        right=("4", HEX_BORDER),
    )
    pb = body.paragraphs[0]
    pb.paragraph_format.space_before = Pt(0)
    pb.paragraph_format.space_after = Pt(0)
    pb.paragraph_format.line_spacing = 1.05
    rb = pb.add_run(code_text)
    rb.font.name = "Consolas"
    rb.font.size = Pt(7.8)
    rb.font.color.rgb = RGB_DARK

    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(4)


def add_inventory_table(doc: Document) -> None:
    headers = ["No", "Subsistem & File Sumber", "Mode Lampiran", "Peran / Fungsi Kunci"]
    rows = [
        ["A.1", "arduino_ide/ServerNode/config.h", "Lengkap (59 baris)", "Pemetaan pin GPIO34/27/25, parameter Wi-Fi/MQTT/OTA, dan ROOT_CA."],
        ["A.2", "arduino_ide/ServerNode/ServerNode.ino", "Potongan Kunci (762 brs)", "Exponential backoff, MQTT TLS + LWT, JSON 12 field, LittleFS, ACK, Web OTA, loop."],
        ["B.1", "server/mosquitto_project.conf", "Lengkap (24 baris)", "Konfigurasi listener Plain (1883) vs TLSv1.2 (8883), auth, dan ACL."],
        ["B.2", "server/mosquitto_acl.txt", "Lengkap (16 baris)", "Pembatasan akses topik untuk ama_node, ama_operator, dan guest_user."],
        ["B.3", "server/generate_certs.py", "Potongan Kunci (203 brs)", "Generator Root CA, Server TLS cert (SAN IPv4), ca_invalid.crt, & header C++."],
        ["C.1", "scripts/recovery_monitor.py", "Potongan Kunci (290 brs)", "Validasi JSON 12 field, deteksi anomali, ACK RTT, dan pencatat CSV (incl. repeatability)."],
        ["C.2", "scripts/analyze_results.py", "Potongan Kunci (123 brs)", "Kalkulasi metrik kuantitatif (msg rate, RSSI, free heap, RTT, jitter) & grafik."],
        ["C.3", "scripts/test_security_suite.py", "Potongan Kunci (257 brs)", "Suite uji otomatis 5 skenario keamanan (TLS valid, CA invalid, auth, & ACL)."],
        ["C.4", "scripts/test_packet_integrity.py", "Potongan Kunci (207 brs)", "Suite uji otomatis 7 skenario injeksi anomali paket melalui TLS :8883."],
        ["D.1", "scripts/web_dashboard.py", "Potongan Kunci (557 brs)", "Backend server Live Web Dashboard (SSE real-time & endpoint API kendali dua arah)."],
    ]
    widths = [1.0, 5.2, 3.1, 7.7]

    tbl = doc.add_table(rows=len(rows) + 1, cols=4)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER

    for c_idx, h in enumerate(headers):
        cell = tbl.rows[0].cells[c_idx]
        set_cell_shading(cell, HEX_GREEN_DARK)
        set_cell_margins(cell, top=70, bottom=70, left=80, right=80)
        set_cell_borders(cell, top=("4", HEX_GREEN_DARK), bottom=("4", HEX_GREEN_DARK), left=("4", HEX_GREEN_DARK), right=("4", HEX_GREEN_DARK))
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER if c_idx == 0 else WD_ALIGN_PARAGRAPH.LEFT
        r = p.add_run(h)
        r.font.name = "Segoe UI"
        r.font.size = Pt(8.8)
        r.font.bold = True
        r.font.color.rgb = RGB_WHITE

    for r_idx, row in enumerate(rows, start=1):
        bg = "FFFFFF" if r_idx % 2 == 1 else HEX_ROW_ALT
        trPr = tbl.rows[r_idx]._tr.get_or_add_trPr()
        trPr.append(OxmlElement("w:cantSplit"))
        for c_idx, val in enumerate(row):
            cell = tbl.rows[r_idx].cells[c_idx]
            set_cell_shading(cell, bg)
            set_cell_margins(cell, top=55, bottom=55, left=80, right=80)
            set_cell_borders(cell)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if c_idx == 0 else WD_ALIGN_PARAGRAPH.LEFT
            r = p.add_run(val)
            r.font.name = "Consolas" if c_idx == 1 else "Segoe UI"
            r.font.size = Pt(8.0 if c_idx == 1 else 8.4)
            r.font.bold = c_idx == 0
            r.font.color.rgb = RGB_GREEN_DARK if c_idx == 0 else RGB_DARK

    set_col_widths(tbl, widths)


def build_docx() -> Path:
    doc = Document()

    # Konfigurasi halaman A4 margin 2.0 cm
    section = doc.sections[0]
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.0)
    section.bottom_margin = Cm(2.0)
    section.left_margin = Cm(2.0)
    section.right_margin = Cm(2.0)
    section.different_first_page_header_footer = True

    # Header & Footer halaman 2+
    hdr_p = section.header.paragraphs[0]
    hdr_p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r_hdr = hdr_p.add_run("Lampiran Program — Node Telemetri Ruang Server ESP32 TLS (SERVER01)")
    r_hdr.font.name = "Segoe UI"
    r_hdr.font.size = Pt(8.0)
    r_hdr.font.italic = True
    r_hdr.font.color.rgb = RGB_MID

    ftr_p = section.footer.paragraphs[0]
    ftr_p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r_f1 = ftr_p.add_run("Halaman ")
    r_f1.font.name = "Segoe UI"
    r_f1.font.size = Pt(8.0)
    r_f1.font.color.rgb = RGB_MID
    r_pg = ftr_p.add_run()
    r_pg.font.name = "Segoe UI"
    r_pg.font.size = Pt(8.0)
    r_pg.font.color.rgb = RGB_GREEN_DARK
    r_pg.font.bold = True
    add_field(r_pg, "PAGE")
    r_f2 = ftr_p.add_run(" dari ")
    r_f2.font.name = "Segoe UI"
    r_f2.font.size = Pt(8.0)
    r_f2.font.color.rgb = RGB_MID
    r_tot = ftr_p.add_run()
    r_tot.font.name = "Segoe UI"
    r_tot.font.size = Pt(8.0)
    r_tot.font.color.rgb = RGB_GREEN_DARK
    r_tot.font.bold = True
    add_field(r_tot, "NUMPAGES")

    # Banner & Tabel Daftar Lampiran
    add_banner(doc)
    add_note_box(
        doc,
        "Catatan Lampiran: Dokumen ini memuat listing lengkap untuk berkas konfigurasi berukuran ringkas serta "
        "potongan kode kunci (fungsi inti) untuk berkas program yang panjang agar fokus pada logika arsitektur, "
        "keamanan TLS/ACL, ketahanan data, dan verifikasi pengujian. Berkas sensitif (ca.key, server.key, passwd.txt) "
        "tidak disertakan demi keamanan kredensial.",
    )
    add_inventory_table(doc)

    # =========================================================================
    # BAGIAN A — FIRMWARE NODE ESP32
    # =========================================================================
    add_section_heading(doc, "Bagian A — Firmware Node ESP32 (arduino_ide/ServerNode/)")

    add_sub_heading(
        doc,
        "A.1 Konfigurasi Hardware, Kredensial, dan Root CA — config.h (Listing Lengkap)",
        "Menetapkan identitas node SERVER01, pin ADC1 GPIO34 (suhu), GPIO27 (pintu), GPIO25 (LED), kredensial MQTT/OTA, "
        "serta sertifikat ROOT_CA PEM. Pada mode produksi/pengujian TLS port 8883, nilai USE_MQTT_TLS diset 1.",
    )
    add_code_block(
        doc,
        "File: PROJECT/arduino_ide/ServerNode/config.h (Baris 1–59 — Lengkap)",
        read_lines("arduino_ide/ServerNode/config.h"),
    )

    add_sub_heading(
        doc,
        "A.2 Program Utama Firmware ESP32 — ServerNode.ino (Potongan Kode Kunci)",
        "Menampilkan 5 blok fungsional inti dari total 762 baris kode: (1) Exponential Backoff & koneksi MQTT TLS tanpa setInsecure(), "
        "(2) akuisisi sensor & pembentuk JSON 12 field, (3) Store-and-Forward LittleFS 64 KB, (4) kendali dua arah + ACK, "
        "dan (5) Web OTA Basic Auth serta loop non-blocking.",
    )

    add_code_block(
        doc,
        "1) Exponential Backoff (1s–30s) & Koneksi MQTT TLS + Last Will — ServerNode.ino (Baris 111–120 & 206–271)",
        read_lines("arduino_ide/ServerNode/ServerNode.ino", 111, 120)
        + "\n\n// --- Bagian koneksi MQTT TLS + Last Will ---\n"
        + read_lines("arduino_ide/ServerNode/ServerNode.ino", 206, 271),
    )

    add_code_block(
        doc,
        "2) Akuisisi Sensor Non-Blocking & Pembentuk Payload JSON 12 Field — ServerNode.ino (Baris 273–327)",
        read_lines("arduino_ide/ServerNode/ServerNode.ino", 273, 327),
    )

    add_code_block(
        doc,
        "3) Store-and-Forward pada LittleFS (Maks 64 KB + Flush Berurutan) — ServerNode.ino (Baris 394–487)",
        read_lines("arduino_ide/ServerNode/ServerNode.ino", 394, 487),
    )

    add_code_block(
        doc,
        "4) Kendali Dua Arah (LED, INTERVAL NVS, PING, FLUSH) & ACK — ServerNode.ino (Baris 132–190)",
        read_lines("arduino_ide/ServerNode/ServerNode.ino", 132, 190),
    )

    add_code_block(
        doc,
        "5) Web OTA Server (HTTP Basic Auth), setup() & loop() Non-Blocking — ServerNode.ino (Baris 509–578 & 664–762)",
        read_lines("arduino_ide/ServerNode/ServerNode.ino", 509, 578)
        + "\n\n// --- Inisialisasi NVS/LittleFS/WiFi/TLS & Main Loop ---\n"
        + read_lines("arduino_ide/ServerNode/ServerNode.ino", 664, 762),
    )

    # =========================================================================
    # BAGIAN B — BROKER MQTT, TLS & TOPIC ACL
    # =========================================================================
    add_section_heading(doc, "Bagian B — Konfigurasi Broker Mosquitto, TLS & Topic ACL (server/)")

    add_sub_heading(
        doc,
        "B.1 Konfigurasi Broker Mosquitto — mosquitto_project.conf (Listing Lengkap)",
        "Mengaktifkan autentikasi wajib (allow_anonymous false), file ACL, listener Plain 1883 (pembanding Wireshark), "
        "dan listener MQTT over TLSv1.2 pada port 8883.",
    )
    add_code_block(
        doc,
        "File: PROJECT/server/mosquitto_project.conf (Baris 1–24 — Lengkap)",
        read_lines("server/mosquitto_project.conf"),
    )

    add_sub_heading(
        doc,
        "B.2 Aturan Hak Akses Topik — mosquitto_acl.txt (Listing Lengkap)",
        "Membatasi hak tulis dan baca per akun agar node sensor tidak dapat memalsukan perintah dan akun tamu tidak dapat mengakses data SERVER01.",
    )
    add_code_block(
        doc,
        "File: PROJECT/server/mosquitto_acl.txt (Baris 1–16 — Lengkap)",
        read_lines("server/mosquitto_acl.txt"),
    )

    add_sub_heading(
        doc,
        "B.3 Pembangkit Sertifikat TLS & SAN IPv4 — generate_certs.py (Potongan Kode Kunci)",
        "Membuat pasangan kunci dan sertifikat Root CA, sertifikat server dengan Subject Alternative Name (IPv4 laptop broker), "
        "ca_invalid.crt untuk uji negatif, dan potongan header C++ root_ca_snippet.h.",
    )
    add_code_block(
        doc,
        "File: PROJECT/server/generate_certs.py (Baris 37–183 — Fungsi generate_all_certs)",
        read_lines("server/generate_certs.py", 37, 183),
    )

    # =========================================================================
    # BAGIAN C — MONITOR, ANALISIS & SUITE PENGUJIAN OTOMATIS
    # =========================================================================
    add_section_heading(doc, "Bagian C — Monitor Telemetry, Analisis Metrik & Suite Pengujian (scripts/)")

    add_sub_heading(
        doc,
        "C.1 Receiver TLS, Validasi Skema & Pencatat CSV — recovery_monitor.py (Potongan Kode Kunci)",
        "Memvalidasi kelengkapan 12 field dan rentang nilai JSON, mendeteksi duplicate_seq, out_of_order, sequence_gap, malformed_json, "
        "serta mengukur ACK RTT pada pengiriman perintah (juga digunakan pada uji repeatability hw_repeat.csv).",
    )
    add_code_block(
        doc,
        "File: PROJECT/scripts/recovery_monitor.py (Baris 56–86 & 88–228 — Validasi & Handler Pesan)",
        read_lines("scripts/recovery_monitor.py", 56, 86)
        + "\n\n"
        + read_lines("scripts/recovery_monitor.py", 88, 228),
    )

    add_sub_heading(
        doc,
        "C.2 Pengolah Log CSV & Generator Grafik — analyze_results.py (Potongan Kode Kunci)",
        "Menghitung message rate, RSSI rata-rata, free heap rata-rata, ACK RTT mean/min/max, jitter, serta mengekspor grafik PNG 4-panel.",
    )
    add_code_block(
        doc,
        "File: PROJECT/scripts/analyze_results.py (Baris 14–104 — Fungsi mean_abs_diff & analyze_csv)",
        read_lines("scripts/analyze_results.py", 14, 104),
    )

    add_sub_heading(
        doc,
        "C.3 Suite Pengujian Keamanan TLS & ACL — test_security_suite.py (Potongan Kode Kunci)",
        "Mengotomatiskan 5 skenario uji keamanan: TLS valid + ACL sah, penolakan ca_invalid.crt, penolakan password salah, "
        "pemblokiran guest_user ke /telemetry, dan pemblokiran ama_node ke /command.",
    )
    add_code_block(
        doc,
        "File: PROJECT/scripts/test_security_suite.py (Baris 114–233 — Fungsi run_suite)",
        read_lines("scripts/test_security_suite.py", 114, 233),
    )

    add_sub_heading(
        doc,
        "C.4 Suite Pengujian Integritas Paket — test_packet_integrity.py (Potongan Kode Kunci)",
        "Menginjeksikan 7 kasus uji (normal, duplikat, sequence gap, out-of-order, malformed JSON, schema error temp=99.5, dan reboot) "
        "untuk memastikan klasifikasi CSV recovery_monitor.py akurat 7/7.",
    )
    add_code_block(
        doc,
        "File: PROJECT/scripts/test_packet_integrity.py (Baris 45–184 — Fungsi run_integrity_suite)",
        read_lines("scripts/test_packet_integrity.py", 45, 184),
    )

    # =========================================================================
    # BAGIAN D — BACKEND LIVE WEB DASHBOARD
    # =========================================================================
    add_section_heading(doc, "Bagian D — Backend Live Web Dashboard (scripts/)")

    add_sub_heading(
        doc,
        "D.1 Hub Telemetri Real-Time & Endpoint HTTP/SSE — web_dashboard.py (Potongan Kode Kunci)",
        "Mengelola koneksi MQTT TLS, penghitungan statistik RTT/jitter dan message rate real-time, serta routing HTTP untuk "
        "Server-Sent Events (/api/stream) dan eksekusi perintah dua arah (/api/command).",
    )
    add_code_block(
        doc,
        "File: PROJECT/scripts/web_dashboard.py (Baris 36–148 & 431–510 — DashboardHub & HTTP Handler)",
        read_lines("scripts/web_dashboard.py", 36, 148)
        + "\n\n# --- HTTP Request Handler (Snapshot, SSE Stream, & Command API) ---\n"
        + read_lines("scripts/web_dashboard.py", 431, 510),
    )

    doc.save(str(OUTPUT_DOCX))
    return OUTPUT_DOCX


if __name__ == "__main__":
    out = build_docx()
    print(f"DOCX berhasil dibuat: {out} ({out.stat().st_size:,} bytes)")
