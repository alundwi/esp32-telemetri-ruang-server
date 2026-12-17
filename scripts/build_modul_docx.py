#!/usr/bin/env python3
"""Membangun PROJECT/Modul_Proyek_Ruang_Server_Final_v4.docx berbasis template v3 untuk prosedur hardware ESP32 fisik."""

from __future__ import annotations

from pathlib import Path

import docx
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor


HEADER_GREEN = "094730"
ROW_ALT_FILL = "F6F9F7"
CODE_BG = "F5F5F5"
BORDER_COLOR = "BFBFBF"


def set_cell_shading(cell, fill_hex: str) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    for child in list(tcPr):
        if child.tag == qn("w:shd"):
            tcPr.remove(child)
    tcPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>'))


def set_cell_margins(cell, top: int = 80, bottom: int = 80, left: int = 110, right: int = 110) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    for child in list(tcPr):
        if child.tag == qn("w:tcMar"):
            tcPr.remove(child)
    tcMar = OxmlElement("w:tcMar")
    for side, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        el = OxmlElement(f"w:{side}")
        el.set(qn("w:w"), str(val))
        el.set(qn("w:type"), "dxa")
        tcMar.append(el)
    tcPr.append(tcMar)


def set_table_borders(table, color: str = BORDER_COLOR) -> None:
    tblPr = table._tbl.tblPr
    for child in list(tblPr):
        if child.tag == qn("w:tblBorders"):
            tblPr.remove(child)
    borders_xml = (
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="6" w:space="0" w:color="{color}"/>'
        f'<w:left w:val="single" w:sz="6" w:space="0" w:color="{color}"/>'
        f'<w:bottom w:val="single" w:sz="6" w:space="0" w:color="{color}"/>'
        f'<w:right w:val="single" w:sz="6" w:space="0" w:color="{color}"/>'
        f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{color}"/>'
        f'<w:insideV w:val="single" w:sz="4" w:space="0" w:color="{color}"/>'
        "</w:tblBorders>"
    )
    tblPr.append(parse_xml(borders_xml))


def set_row_cant_split(row) -> None:
    trPr = row._tr.get_or_add_trPr()
    if trPr.find(qn("w:cantSplit")) is None:
        trPr.append(OxmlElement("w:cantSplit"))


def set_row_header(row) -> None:
    trPr = row._tr.get_or_add_trPr()
    if trPr.find(qn("w:tblHeader")) is None:
        trPr.append(OxmlElement("w:tblHeader"))


def add_styled_table(
    doc: docx.Document,
    headers: list[str],
    rows_data: list[list[str]],
    col_widths_in: list[float],
    font_size_pt: float = 9.0,
) -> None:
    table = doc.add_table(rows=1 + len(rows_data), cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    set_table_borders(table)

    hdr_row = table.rows[0]
    set_row_cant_split(hdr_row)
    set_row_header(hdr_row)
    for col_idx, heading in enumerate(headers):
        cell = hdr_row.cells[col_idx]
        cell.width = Inches(col_widths_in[col_idx])
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_shading(cell, HEADER_GREEN)
        set_cell_margins(cell, top=90, bottom=90, left=110, right=110)
        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        run = p.add_run(heading)
        run.bold = True
        run.font.size = Pt(font_size_pt)
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    for row_idx, rdata in enumerate(rows_data, start=1):
        row = table.rows[row_idx]
        set_row_cant_split(row)
        for col_idx, text in enumerate(rdata):
            cell = row.cells[col_idx]
            cell.width = Inches(col_widths_in[col_idx])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.TOP
            if row_idx % 2 == 0:
                set_cell_shading(cell, ROW_ALT_FILL)
            set_cell_margins(cell, top=75, bottom=75, left=110, right=110)
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.15
            run = p.add_run(text)
            run.font.size = Pt(font_size_pt)
            if col_idx == 0 and headers[0] in {"No.", "Komponen / Pin Asal", "Kategori"}:
                run.bold = True

    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(4)


def add_section_heading(doc: docx.Document, title: str) -> None:
    p = doc.add_paragraph(title, style="ModuleSection")
    p.paragraph_format.keep_with_next = True


def add_subheading(doc: docx.Document, title: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(title)
    r.bold = True
    r.font.size = Pt(11.0)
    r.font.color.rgb = RGBColor(0x09, 0x47, 0x30)


def add_numbered_step(doc: docx.Document, number: int, text: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Inches(0.32)
    p.paragraph_format.first_line_indent = Inches(-0.24)
    p.paragraph_format.space_before = Pt(1.5)
    p.paragraph_format.space_after = Pt(2.5)
    p.paragraph_format.line_spacing = 1.18
    r_num = p.add_run(f"{number}. ")
    r_num.bold = True
    r_num.font.size = Pt(10.0)
    r_txt = p.add_run(text)
    r_txt.font.size = Pt(10.0)


def add_code_block(doc: docx.Document, code: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.left_indent = Inches(0.10)
    p.paragraph_format.right_indent = Inches(0.10)
    p.paragraph_format.line_spacing = 1.05
    pPr = p._p.get_or_add_pPr()
    pPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:val="clear" w:color="auto" w:fill="{CODE_BG}"/>'))
    pPr.append(
        parse_xml(
            f'<w:pBdr {nsdecls("w")}>'
            f'<w:top w:val="single" w:sz="4" w:space="6" w:color="{BORDER_COLOR}"/>'
            f'<w:left w:val="single" w:sz="4" w:space="8" w:color="{BORDER_COLOR}"/>'
            f'<w:bottom w:val="single" w:sz="4" w:space="6" w:color="{BORDER_COLOR}"/>'
            f'<w:right w:val="single" w:sz="4" w:space="8" w:color="{BORDER_COLOR}"/>'
            "</w:pBdr>"
        )
    )
    r = p.add_run(code)
    r.font.name = "Courier New"
    r.font.size = Pt(8.5)


def build_modul_v4(project_dir: Path) -> Path:
    src_docx = project_dir / "Modul_Proyek_Ruang_Server_Final_v3.docx"
    out_docx = project_dir / "Modul_Proyek_Ruang_Server_Final_v4.docx"
    wiring_img = project_dir / "docs" / "rangkaian_esp32_hd.png"

    if not src_docx.exists():
        raise FileNotFoundError(f"Template v3 tidak ditemukan: {src_docx}")
    if not wiring_img.exists():
        raise FileNotFoundError(f"Gambar rangkaian HD tidak ditemukan: {wiring_img}")

    doc = docx.Document(str(src_docx))
    body = doc.element.body
    banner_tbl = doc.tables[0]._tbl
    for child in list(body):
        if child is banner_tbl or child.tag == qn("w:sectPr"):
            continue
        body.remove(child)

    # ----------------------------------------------------------
    # 1. TUJUAN
    # ----------------------------------------------------------
    add_section_heading(doc, "Tujuan")
    tujuan_items = [
        "Menghasilkan sistem networked embedded ruang server berbasis ESP32 fisik yang berfungsi end-to-end dari akuisisi sensor hingga dashboard monitoring dan kendali dua arah.",
        "Membuktikan keamanan data telemetri dan kendali menggunakan enkripsi Transport Layer Security (TLS tanpa setInsecure()), autentikasi klien, serta Topic Access Control (ACL).",
        "Menunjukkan ketahanan dan persistensi data melalui mekanisme Exponential Backoff, Store-and-Forward pada LittleFS, Last Will, dan penyimpanan konfigurasi NVS (Preferences) saat terjadi gangguan jaringan maupun catu daya.",
        "Mengimplementasikan pemeliharaan firmware jarak jauh tanpa kabel melalui Web Over-The-Air (OTA) Update yang terautentikasi pada partisi flash dual-OTA.",
        "Mengevaluasi kinerja jaringan secara kuantitatif (ACK RTT, jitter, message rate, RSSI pada variasi jarak/penghalang, serta paket integritas) dan mempertahankan keputusan desain berbasis bukti uji.",
    ]
    for item in tujuan_items:
        p = doc.add_paragraph(item, style="List Bullet")
        p.paragraph_format.space_before = Pt(1)
        p.paragraph_format.space_after = Pt(2)

    # ----------------------------------------------------------
    # 2. ALAT, BAHAN, DAN PERANGKAT LUNAK
    # ----------------------------------------------------------
    add_section_heading(doc, "Alat, Bahan, dan Perangkat Lunak")
    add_styled_table(
        doc,
        ["Kategori", "Komponen / Perangkat", "Spesifikasi & Fungsi"],
        [
            ["Perangkat Keras", "ESP32 DevKit (V1 / C-V4)", "Mikrokontroler Wi-Fi 2,4 GHz STA, ADC1 12-bit, Flash 4 MB (skema partisi dual-OTA + LittleFS)."],
            ["Perangkat Keras", "Potensiometer 10 k\u03a9", "Sensor analog simulasi suhu ruang server (15,00\u201345,00 \u00b0C) terhubung ke catu 3,3 V dan GPIO34."],
            ["Perangkat Keras", "Push Button Tactile", "Sensor digital simulasi status pintu rak server (INPUT_PULLUP, aktif LOW) pada GPIO27."],
            ["Perangkat Keras", "LED Merah + Resistor 220\u2013330 \u03a9", "Aktuator indikator bahaya ruang server pada GPIO25."],
            ["Perangkat Keras", "Breadboard, Kabel Jumper, Kabel USB Data", "Media perakitan rangkaian fisik dan flashing awal via port COM/UART."],
            ["Jaringan & Server", "Access Point / Hotspot Wi-Fi 2,4 GHz & Laptop Server", "Jaringan WLAN lokal 2,4 GHz serta host broker MQTT dan monitoring (Wajib 2,4 GHz; ESP32 klasik tidak mendukung 5 GHz-only)."],
            ["Perangkat Lunak", "Arduino IDE + Board Package ESP32", "Kompilasi sketch, pengaturan Partition Scheme Minimal SPIFFS (with OTA), Serial Monitor 115200 bps, dan Export Compiled Binary (.bin)."],
            ["Perangkat Lunak", "Eclipse Mosquitto + OpenSSL/Cert Generator", "Broker MQTT dengan listener Plain (1883, pembanding), TLS (8883, ca.crt/server.crt), passwd.txt, dan mosquitto_acl.txt."],
            ["Perangkat Lunak", "Wireshark & Python 3 (paho-mqtt, matplotlib)", "Capture paket WLAN 1883 vs 8883, logger CSV, uji integritas & keamanan, web dashboard live, serta pembuatan grafik metrik."],
        ],
        [1.15, 2.15, 3.35],
        font_size_pt=8.8,
    )

    # ----------------------------------------------------------
    # 3. LANGKAH PERCOBAAN — RANGKAIAN HARDWARE
    # ----------------------------------------------------------
    add_section_heading(doc, "Langkah Percobaan")
    add_subheading(doc, "Rangkaian Node ESP32 Fisik")

    img_p = doc.add_paragraph()
    img_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    img_p.paragraph_format.space_before = Pt(4)
    img_p.paragraph_format.space_after = Pt(3)
    img_p.paragraph_format.keep_with_next = True
    img_p.add_run().add_picture(str(wiring_img), width=Inches(6.35))

    cap_p = doc.add_paragraph()
    cap_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap_p.paragraph_format.space_before = Pt(0)
    cap_p.paragraph_format.space_after = Pt(6)
    r_cap = cap_p.add_run(
        "Gambar 1. Rangkaian Node ESP32 fisik (SERVER01): Potensiometer 10 k\u03a9 ke GPIO34 (simulasi suhu), "
        "Push Button ke GPIO27 (simulasi pintu), serta Resistor 220\u2013330 \u03a9 dan LED ke GPIO25 (indikator bahaya/aktuator)."
    )
    r_cap.italic = True
    r_cap.font.size = Pt(8.8)

    add_styled_table(
        doc,
        ["Komponen / Pin Asal", "Pin Tujuan", "Keterangan"],
        [
            ["ESP32 3V3", "Potensiometer kaki luar 1", "Catu 3,3 V. JANGAN hubungkan ke 5V/VIN karena batas maksimum ADC ESP32 adalah 3,3 V."],
            ["ESP32 GND", "Potensiometer kaki luar 2", "Referensi ground bersama (Common GND)."],
            ["Potensiometer wiper (tengah)", "GPIO34", "Input ADC1 12-bit (simulasi suhu 15\u201345 \u00b0C); tetap stabil ketika Wi-Fi aktif."],
            ["Push button kaki 1", "GPIO27", "Input digital mode INPUT_PULLUP (simulasi pintu; terbaca 1/TERBUKA saat ditekan ke GND)."],
            ["Push button kaki 2", "ESP32 GND", "Terhubung ke jalur Common GND agar logic menjadi LOW saat tombol ditekan."],
            ["GPIO25", "Anoda LED (+) via resistor 220\u2013330 \u03a9", "Output aktuator indikator bahaya / alarm ruang server."],
            ["Katoda LED (-)", "ESP32 GND", "Terhubung ke jalur Common GND."],
        ],
        [1.95, 2.05, 2.65],
        font_size_pt=8.8,
    )

    # ----------------------------------------------------------
    # 4. PROGRAM YANG DIGUNAKAN
    # ----------------------------------------------------------
    add_section_heading(doc, "Program yang Digunakan")
    intro_code = doc.add_paragraph(
        "Firmware pada ESP32 fisik mengintegrasikan seluruh fitur Modul 1\u20136: akuisisi sensor non-blocking (millis()), "
        "payload JSON 12 field (memuat status dan error), penyimpanan konfigurasi NVS (Preferences), "
        "Store-and-Forward pada LittleFS dengan batas 64 KB, Exponential Backoff (1s \u2192 30s), "
        "MQTT over TLS menggunakan WiFiClientSecure::setCACert(ROOT_CA) tanpa setInsecure(), "
        "Last Will, perintah dua arah (LED, INTERVAL, PING, FLUSH) beserta ACK, serta Web OTA terautentikasi (HTTP Basic Auth)."
    )
    intro_code.paragraph_format.space_before = Pt(2)
    intro_code.paragraph_format.space_after = Pt(4)

    code_snippet = (
        "/*\n"
        " * Proyek: Node Telemetri Ruang Server Terenkripsi (MQTT TLS), Topic ACL,\n"
        " *         Store-and-Forward (LittleFS), Exponential Backoff, dan Web OTA\n"
        " * Integrasi: M4_03 (MQTT + ACK), M6_01 (Resilient Buffer), M6_02 (TLS), M6_03 (Web OTA)\n"
        " */\n"
        "#include <Arduino.h>\n"
        "#include <WiFi.h>\n"
        "#include <WiFiClientSecure.h>\n"
        "#include <PubSubClient.h>\n"
        "#include <Preferences.h>\n"
        "#include <LittleFS.h>\n"
        "#include <WebServer.h>\n"
        "#include <ESPmDNS.h>\n"
        "#include <Update.h>\n\n"
        "const char *WIFI_SSID     = \"GANTI_SSID_WIFI_2_4GHZ\";\n"
        "const char *WIFI_PASSWORD = \"GANTI_PASSWORD_WIFI\";\n"
        "const char *MQTT_HOST     = \"192.168.1.100\";   // IPv4 adapter Wi-Fi laptop broker\n"
        "const uint16_t MQTT_PORT  = 8883;              // 8883 (TLS) atau 1883 (Plain pembanding)\n"
        "const char *MQTT_USER     = \"ama_node\";\n"
        "const char *MQTT_PASSWORD = \"GANTI_PASSWORD_MQTT\";\n\n"
        "const char *OTA_HOSTNAME  = \"ama-ruangserver\";\n"
        "const char *OTA_USERNAME  = \"admin\";\n"
        "const char *OTA_PASSWORD  = \"GANTI_PASSWORD_OTA_KUAT\";\n"
        "const char *FIRMWARE_VER  = \"1.0.0-tls\";\n\n"
        "static const char ROOT_CA[] PROGMEM = R\"EOF(\n"
        "-----BEGIN CERTIFICATE-----\n"
        "TEMPEL_ISI_CA_CRT_DARI_BROKER_MOSQUITTO_DISINI\n"
        "-----END CERTIFICATE-----\n"
        ")EOF\";\n\n"
        "const char NODE_ID[] = \"SERVER01\";\n"
        "const int POT_PIN = 34;     // ADC1 input (suhu)\n"
        "const int BUTTON_PIN = 27;  // INPUT_PULLUP (pintu)\n"
        "const int LED_PIN = 25;     // Output indikator bahaya\n"
        "const float TEMP_WARN_C = 32.0f;\n"
        "const float TEMP_ALARM_C = 38.0f;\n\n"
        "// Hierarki topik resmi: pens/ama/resilient/SERVER01/{telemetry,status,command,ack}\n"
        "// Format JSON final /telemetry (12 field):\n"
        "// {\"node\":\"SERVER01\",\"seq\":101,\"uptime_ms\":215442,\"boot_count\":2,\n"
        "//  \"pot_adc\":2048,\"temp_c\":30.00,\"door\":0,\"led\":0,\"rssi\":-55,\n"
        "//  \"free_heap\":210000,\"status\":\"OK\",\"err\":\"NONE\"}\n\n"
        "WiFiClientSecure networkClient;  // Wajib panggil networkClient.setCACert(ROOT_CA), TANPA setInsecure()\n"
        "PubSubClient mqttClient(networkClient);\n"
        "Preferences preferences;         // Menyimpan interval sampling & boot_count di NVS\n"
        "WebServer otaServer(80);         // Web OTA dengan autentikasi HTTP Basic Auth\n"
    )
    add_code_block(doc, code_snippet)

    # ----------------------------------------------------------
    # 5. PROSEDUR PRAKTIKUM (100% HARDWARE)
    # ----------------------------------------------------------
    add_section_heading(doc, "Prosedur Praktikum (Pengujian Hardware ESP32 Fisik)")

    # Tahap 1
    add_subheading(doc, "Tahap 1 \u2014 Persiapan Hardware, Broker Mosquitto TLS/ACL, dan Flashing Awal")
    t1_steps = [
        "Rakit potensiometer 10 k\u03a9, push button, resistor 220\u2013330 \u03a9, dan LED merah pada breadboard sesuai Gambar 1 dan Tabel Wiring. Sebelum mencolokkan kabel USB, pastikan jalur 3V3 dan GND tidak hubung singkat (short) dan potensiometer tidak terhubung ke pin 5V/VIN.",
        "Hubungkan laptop server ke Access Point / Hotspot Wi-Fi 2,4 GHz. Jalankan perintah ipconfig di PowerShell untuk mencatat alamat IPv4 adapter Wi-Fi (misalnya 192.168.1.100).",
        "Pastikan sertifikat TLS broker (ca.crt dan server.crt dengan Subject Alternative Name/SAN berisi IPv4 Wi-Fi laptop), file kredensial (passwd.txt), serta aturan Topic ACL (mosquitto_acl.txt untuk akun ama_node, ama_operator, dan guest_user) sudah dibuat. Hentikan service Mosquitto bawaan Windows jika aktif (net stop mosquitto), lalu jalankan broker proyek (port Plain 1883 dan TLS 8883) serta izinkan akses pada Windows Firewall profil Private.",
        "Pada sketch firmware ESP32 di Arduino IDE, isi WIFI_SSID/WIFI_PASSWORD (jaringan 2,4 GHz yang sama dengan laptop), MQTT_HOST sesuai IPv4 laptop, kredensial ama_node, password OTA yang kuat, serta tempel isi sertifikat ca.crt secara utuh ke variabel ROOT_CA (format multi-baris PEM yang valid, tanpa menggunakan setInsecure()).",
        "Pada Arduino IDE, atur board ESP32 dan pilih Tools > Partition Scheme > Minimal SPIFFS (1.9MB APP with OTA/190KB SPIFFS) atau Default 4MB with spiffs. PERHATIAN: Jangan memilih \"Huge APP\" karena skema Huge APP tidak memiliki slot partisi OTA sehingga fitur Web OTA akan gagal.",
        "Hubungkan ESP32 ke laptop melalui kabel USB data, pilih port COM yang tepat, lalu klik Upload. Setelah selesai, buka Serial Monitor pada baud rate 115200 bps dan pastikan muncul pesan \"LittleFS mounted successfully\", \"STATE Wi-Fi connected IP=...\", \"STATE MQTT online\", dan baris \"PUBLISH live seq=...\". Catat alamat IP lokal ESP32 untuk pengujian OTA.",
    ]
    for idx, st in enumerate(t1_steps, start=1):
        add_numbered_step(doc, idx, st)

    # Tahap 2
    add_subheading(doc, "Tahap 2 \u2014 Pengujian Web OTA (Positif, Negatif, dan Verifikasi Versi)")
    t2_steps = [
        "Pastikan laptop dan ESP32 berada pada subnet Wi-Fi 2,4 GHz yang sama. Buka web browser lalu akses http://<IP_ESP32>/ (atau http://ama-ruangserver.local/ bila mDNS didukung jaringan).",
        "Uji Keamanan Akses (Negatif 1): Ketika dialog login muncul, klik Cancel atau masukkan password salah. Pastikan akses ditolak dengan HTTP 401 Unauthorized.",
        "Uji Penolakan File Invalid (Negatif 2): Login menggunakan kredensial OTA yang benar hingga halaman \"ESP32 Firmware Update\" terbuka. Coba unggah file selain binary firmware ESP32 (misalnya file teks .txt). Pastikan sistem menolak pembaruan dengan respons \"UPDATE FAILED\" dan firmware lama tetap berjalan normal.",
        "Siapkan firmware baru di Arduino IDE dengan menaikkan nilai FIRMWARE_VER (misalnya dari \"1.0.0-tls\" menjadi \"1.0.1-tls\"), lalu pilih menu Sketch > Export Compiled Binary untuk menghasilkan file .bin baru.",
        "Uji Pembaruan Nirkabel (Positif): Pilih file .bin hasil kompilasi baru tersebut pada halaman Web OTA lalu klik \"Upload firmware\". Jangan mencabut kabel USB/catu daya ESP32 selama proses flashing berlangsung.",
        "Tunggu hingga browser menampilkan \"UPDATE OK; ESP32 akan restart\". Verifikasi pada Serial Monitor dan pesan MQTT topik pens/ama/resilient/SERVER01/status serta .../ack bahwa ESP32 berhasil boot mandiri dengan versi firmware terbaru (\"1.0.1-tls\") serta nilai boot_count bertambah.",
    ]
    for idx, st in enumerate(t2_steps, start=1):
        add_numbered_step(doc, idx, st)

    # Tahap 3
    add_subheading(doc, "Tahap 3 \u2014 Pengujian Keamanan Jaringan (Plain vs TLS, CA Invalid, Auth & Topic ACL)")
    t3_steps = [
        "Uji Pembanding Plain MQTT (Port 1883): Flash sementara konfigurasi port 1883 tanpa TLS atau aktifkan listener Plain. Buka Wireshark pada adapter Wi-Fi laptop dengan filter \"tcp.port == 1883\", rekam minimal 20\u201350 paket, verifikasi payload JSON telemetri terbaca jelas sebagai plain text, lalu simpan capture ke folder captures.",
        "Uji Enkripsi TLS (Port 8883): Kembalikan ESP32 ke mode TLS port 8883. Rekam trafik pada adapter Wi-Fi dengan filter \"tcp.port == 8883\". Amati proses TLS Handshake (Client Hello, Server Hello/Certificate) dan pastikan seluruh paket publish selanjutnya bertipe \"Application Data\" sehingga isi JSON maupun kredensial tidak dapat dibaca (ciphertext).",
        "Uji Sertifikat CA Invalid pada Hardware: Ubah sementara 1 karakter isi ROOT_CA pada sketch lalu unggah ke ESP32. Verifikasi pada Serial Monitor bahwa koneksi TLS ke port 8883 gagal melakukan handshake (verifikasi sertifikat menolak server palsu), kemudian kembalikan ROOT_CA yang valid.",
        "Uji Penolakan Autentikasi Salah: Gunakan klien MQTT (misalnya mosquitto_pub atau script uji keamanan) untuk terhubung ke port 8883 memakai username/password salah. Pastikan Mosquitto menolak koneksi dengan CONNACK \"Not authorized\".",
        "Uji Penegakan Topic ACL: Uji akun guest_user untuk mem-publish ke pens/ama/resilient/SERVER01/telemetry, serta akun ama_node untuk mem-publish ke pens/ama/resilient/SERVER01/command. Pastikan broker menolak publish tersebut (log Mosquitto menampilkan \"Denied PUBLISH ... rc=135\") dan subscriber ama_operator tidak menerima paket injeksi tersebut.",
    ]
    for idx, st in enumerate(t3_steps, start=1):
        add_numbered_step(doc, idx, st)

    # Tahap 4
    add_subheading(doc, "Tahap 4 \u2014 Pengujian Keandalan & Fault Injection (Backoff, LittleFS, Last Will, NVS)")
    t4_steps = [
        "Aturan Pencatatan Wajib: Untuk setiap gangguan di bawah ini, catat 5 parameter (waktu mulai gangguan, waktu deteksi sistem, respons sistem, jumlah data yang terpengaruh, dan waktu pemulihan) serta SIMPAN semua log kegagalan awal (jangan dihapus) agar bukti sebelum dan sesudah perbaikan defect dapat dibandingkan.",
        "Fault Injection 1 \u2014 Broker Mati (45\u201360 detik): Saat ESP32 mengirim telemetri normal, hentikan proses Mosquitto di laptop (Ctrl+C). Amati Serial Monitor: pastikan mikrokontroler tidak hang, menjalankan Exponential Backoff (1s \u2192 2s \u2192 4s \u2192 8s \u2192 16s \u2192 30s), dan menyimpan seluruh sampel ke memori LittleFS (\"BUFFER stored seq=...\") sambil memutar potensiometer dan menekan push button fisik beberapa kali.",
        "Jalankan kembali broker Mosquitto. Verifikasi munculnya \"STATE MQTT online (recovery_ms=...)\" dan \"BUFFER flushed count=... remaining=0\". Periksa CSV monitor/dashboard untuk memastikan seluruh data tertahan masuk berurutan tanpa sequence gap.",
        "Fault Injection 2 \u2014 Access Point / Hotspot Wi-Fi Mati (60 detik): Matikan Access Point atau hotspot Wi-Fi. Amati log backoff koneksi Wi-Fi pada Serial Monitor serta penyimpanan paket offline ke LittleFS, lalu hidupkan kembali AP dan catat waktu pemulihan Wi-Fi, MQTT, serta durasi flush.",
        "Fault Injection 3 \u2014 Cabut Daya / Reset Node Mendadak: Ubah interval sampling terlebih dahulu menjadi 1000 ms melalui command MQTT, lalu cabut catu daya USB ESP32 atau tekan tombol EN/Reset. Tunggu melewati keep-alive (30 detik) dan pastikan monitor mencatat Last Will \"offline\" pada topik status, lalu hubungkan kembali daya untuk memverifikasi boot_count bertambah dan interval 1000 ms tetap tersimpan di NVS Preferences.",
    ]
    for idx, st in enumerate(t4_steps, start=1):
        add_numbered_step(doc, idx, st)

    # Tahap 5
    add_subheading(doc, "Tahap 5 \u2014 Kendali Dua Arah, Packet Integrity, Kinerja Jaringan, Uji 30 Menit & Live Dashboard")
    t5_steps = [
        "Jalankan monitor CSV (recovery_monitor.py) atau Web Dashboard live (web_dashboard.py) yang terhubung ke Mosquitto port 8883 menggunakan akun ama_operator, lalu buka dashboard melalui browser (http://127.0.0.1:8050) untuk demonstrasi live tanpa data rekaman.",
        "Pengujian Kendali Dua Arah: Kirim perintah \"LED=1\", \"LED=0\", \"INTERVAL=1000\", \"PING\", dan \"FLUSH\" ke topik pens/ama/resilient/SERVER01/command. Pastikan LED fisik pada GPIO25 merespons seketika, node membalas JSON ke topik pens/ama/resilient/SERVER01/ack (status OK/PONG/ACCEPTED), serta nilai ACK RTT dan jitter tercatat otomatis.",
        "Pengujian Packet Integrity: Uji kemampuan receiver/dashboard mendeteksi dan mencatat anomali paket secara terpisah: normal (telemetry), duplikat (duplicate_seq), urut terbalik (out_of_order), selisih nomor urut (sequence_gap), JSON rusak (malformed_json), kesalahan rentang/schema (schema_error), serta reset boot yang sah (telemetry:reboot).",
        "Pengujian Kinerja Jaringan (Variasi Jarak & Interval): Lakukan perekaman minimal 50\u2013100 sampel per skenario pada 3 posisi node terhadap Access Point (dekat \u00b11\u20132 m LOS, sedang \u00b15 m terhalang 1 dinding, dan jauh \u00b110 m) serta pada 3 variasi interval (500, 1000, 2000 ms). Proses file CSV dengan analyze_results.py untuk menghasilkan metrik RSSI rata-rata, message rate, packet loss, ACK RTT, free_heap, dan grafik PNG.",
        "Integration Test 30 Menit & Uji Repeatability: Jalankan sistem end-to-end secara kontinu minimal 30 menit sambil memantau kestabilan free_heap dan 0 sequence gap pada kondisi normal. Setelah selesai, minta rekan kelompok lain mengulang salah satu skenario pengukuran mengikuti dokumen ini untuk membuktikan kesebandingan hasil (repeatability).",
    ]
    for idx, st in enumerate(t5_steps, start=1):
        add_numbered_step(doc, idx, st)

    # ----------------------------------------------------------
    # 6. PENGUJIAN (10 BUTIR RUBRIK HALAMAN 98-99)
    # ----------------------------------------------------------
    add_section_heading(doc, "Pengujian")
    add_styled_table(
        doc,
        ["No.", "Butir Pengujian", "Prosedur Pengujian", "Hasil yang Diharapkan", "Hasil Aktual / Status"],
        [
            ["1", "Akuisisi & End-to-End Telemetry", "Jalankan node fisik ESP32 menuju Mosquitto TLS dan dashboard/logger CSV; gerakkan potensiometer & tekan push button.", "Payload JSON 12 field (termasuk status & err) diterima berurutan dengan sequence tervalidasi.", ""],
            ["2", "Kendali Dua Arah & ACK", "Kirim command LED=1, LED=0, INTERVAL=1000, PING, dan FLUSH ke topik .../command.", "LED fisik GPIO25 berubah real-time; node mengirim ACK JSON ke .../ack dan RTT tercatat.", ""],
            ["3", "Packet Integrity", "Injeksi paket duplicate, gap, out-of-order, malformed JSON, schema error, dan skenario reboot.", "Monitor/dashboard membedakan semua kategori anomali tanpa crash.", ""],
            ["4", "Kinerja Jaringan & Variasi Kondisi", "Ambil 50\u2013100 sampel pada 3 jarak (dekat, sedang, jauh) dan 3 interval (500, 1000, 2000 ms).", "Dataset CSV & grafik PNG merangkum RSSI avg, msg/s, ACK RTT, jitter, loss %, dan free_heap.", ""],
            ["5", "Enkripsi TLS (1883 vs 8883) & CA Invalid", "Rekam Wireshark tcp.port == 1883 vs 8883, lalu uji 1 karakter ROOT_CA dirusak pada ESP32.", "Port 1883 plain text vs 8883 terenkripsi (Application Data); CA invalid gagal handshake.", ""],
            ["6", "Autentikasi & Topic ACL", "Uji password salah, guest_user publish ke telemetry, dan ama_node publish ke command.", "Kredensial salah ditolak Not authorized; pelanggaran topik ditolak broker (Denied PUBLISH rc=135).", ""],
            ["7", "Fault Injection & Recovery", "Putuskan broker, matikan AP Wi-Fi, dan cabut daya ESP32 satu per satu sambil catat 5 parameter wajib.", "Backoff 1s\u219230s aktif, data disimpan ke LittleFS lalu di-flush 0 loss, Last Will offline & NVS bertahan.", ""],
            ["8", "Web OTA Update & Maintainability", "Uji akses tanpa login, unggah file non-.bin, lalu unggah .bin versi baru (1.0.1-tls) via browser.", "Tanpa login ditolak 401; file invalid UPDATE FAILED; .bin valid UPDATE OK dan versi naik mandiri.", ""],
            ["9", "Integration Test 30 Menit", "Jalankan pipeline hardware end-to-end kontinu minimal 30 menit dan catat semua defect.", "Sistem stabil tanpa memory leak; seluruh defect dicatat beserta bukti before & after.", ""],
            ["10", "Repeatability & Pertahanan Teknis", "Minta penguji lain mengulang 1 skenario uji dan siapkan bukti metrik untuk setiap keputusan desain.", "Hasil pengulangan sebanding dan pilihan format, protokol, interval, topologi, buffer, serta keamanan terbukti oleh data.", ""],
        ],
        [0.42, 1.35, 1.75, 1.88, 1.25],
        font_size_pt=8.4,
    )

    # ----------------------------------------------------------
    # 7. TROUBLESHOOTING HARDWARE
    # ----------------------------------------------------------
    add_section_heading(doc, "Troubleshooting Hardware")
    add_styled_table(
        doc,
        ["Gejala", "Kemungkinan Penyebab", "Tindakan Pemeriksaan"],
        [
            ["ESP32 gagal terhubung ke Wi-Fi", "Hotspot/AP bekerja pada frekuensi 5 GHz-only atau SSID/password salah.", "Aktifkan band 2,4 GHz pada AP/hotspot dan periksa kredensial pada sketch."],
            ["MQTT TLS gagal terhubung (code=-2)", "IPv4 laptop berubah, Windows Firewall memblokir port 8883, atau SAN server.crt tidak memuat IP baru.", "Jalankan ipconfig, buat ulang sertifikat SAN dengan IP terbaru, dan izinkan port 8883 pada Firewall Private."],
            ["TLS gagal walau ROOT_CA benar", "Waktu sistem ESP32 belum sinkron NTP sehingga validitas sertifikat dianggap belum berlaku.", "Pastikan Wi-Fi memiliki akses NTP atau sinkronkan jam dengan SNTP sebelum TLS handshake."],
            ["LittleFS gagal mount atau Web OTA error", "Partition Scheme salah (misalnya memakai Huge APP yang tidak memiliki slot OTA).", "Ubah Partition Scheme ke Minimal SPIFFS (with OTA) lalu upload ulang via kabel USB satu kali."],
            ["Halaman Web OTA tidak terbuka via .local", "Jaringan hotspot memblokir mDNS atau laptop berada di subnet berbeda.", "Akses langsung menggunakan alamat IP ESP32 (http://<IP_ESP32>/) yang tercetak di Serial Monitor."],
            ["Nilai suhu ADC tidak berubah / mentok", "Kabel wiper potensiometer salah pin atau catu diambil dari 5V/VIN.", "Pastikan kaki luar pot ke 3V3 & GND, dan kaki wiper masuk ke GPIO34 (ADC1)."],
        ],
        [1.85, 2.25, 2.55],
        font_size_pt=8.6,
    )

    doc.save(str(out_docx))
    return out_docx


if __name__ == "__main__":
    proj = Path(__file__).resolve().parent.parent
    result = build_modul_v4(proj)
    print(f"Modul v4 tersimpan: {result}")
