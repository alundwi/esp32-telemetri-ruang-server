# Telemetri Ruang Server dengan ESP32

Proyek ini menggunakan ESP32 untuk memantau suhu simulasi dan status pintu ruang server. Node mengirim telemetri melalui MQTT, menerima perintah untuk LED, dan mendukung simulasi Wokwi serta broker Mosquitto lokal dengan MQTT over TLS.

## Diagram rangkaian

![Diagram rangkaian node telemetri ESP32](docs/rangkaian_esp32_hd.png)

Diagram juga tersedia dalam format [SVG](docs/rangkaian_esp32_hd.svg).

### Sambungan komponen

| Komponen | Sambungan |
|---|---|
| Potensiometer 10 kΩ | Kaki luar ke `3V3` dan `GND`; kaki tengah (wiper) ke `GPIO34`. |
| Push button | Satu kaki ke `GPIO27`, kaki lainnya ke `GND`. Firmware mengaktifkan `INPUT_PULLUP`, jadi tombol aktif saat ditekan. |
| LED indikator | `GPIO25` ke resistor `220–330 Ω`, lalu ke anoda LED; katoda LED ke `GND`. |
| Ground | Semua komponen berbagi `GND` dengan ESP32. |

**Penting:** gunakan tegangan logika 3,3 V. Jangan hubungkan potensiometer atau GPIO ESP32 ke 5 V/VIN. `GPIO34` adalah pin input-only dan dapat dipakai sebagai ADC saat Wi-Fi aktif.

## Struktur proyek

| Folder | Isi |
|---|---|
| `firmware/` | Firmware PlatformIO, konfigurasi dan diagram Wokwi. |
| `arduino_ide/` | Sketch untuk Arduino IDE. |
| `server/` | Skrip sertifikat, konfigurasi Mosquitto, dan Topic ACL. |
| `scripts/` | Dashboard, monitor, dan alat pengujian. |
| `docs/` | Dokumentasi teknis dan prosedur pengujian. |
| `test_results/` | Hasil pengujian lokal. |

## Persiapan

- ESP32 DevKit, kabel USB, potensiometer 10 kΩ, push button, LED, resistor 220–330 Ω, dan kabel jumper untuk pengujian hardware.
- VS Code dengan ekstensi **PlatformIO IDE**. Pasang juga ekstensi **Wokwi Simulator** untuk simulasi.
- Python 3.10 atau lebih baru. Untuk skrip server dan pengujian:
  ```powershell
  python -m pip install cryptography paho-mqtt matplotlib
  ```
- Mosquitto untuk menjalankan broker lokal.

Jalankan perintah berikut dari PowerShell di folder utama project.

## Prosedur A — Simulasi Wokwi

1. Buka folder `firmware` di VS Code.
2. Dari terminal dengan working directory `firmware`, build firmware simulasi:
   ```powershell
   pio run -e esp32_sim
   ```
3. Tekan `F1`, lalu pilih **Wokwi: Start Simulator**.
4. Putar potensiometer virtual untuk mengubah pembacaan `GPIO34`; tekan tombol virtual untuk mengubah status pintu pada `GPIO27`; uji LED pada `GPIO25`.

Mode simulasi menggunakan konfigurasi Wokwi di `firmware/include/config.h`. Broker publik simulasi bukan untuk mengirim data sensitif.

## Prosedur B — Menyiapkan broker Mosquitto lokal

Jalankan perintah pada bagian ini dari folder utama `PROJECT`.

1. Hubungkan laptop broker dan ESP32 ke jaringan Wi-Fi 2,4 GHz yang sama. Cari alamat IPv4 laptop dengan:
   ```powershell
   ipconfig
   ```
2. Di PowerShell yang sama, isi password unik untuk akun broker. Username broker sudah ditetapkan dan harus sesuai dengan aturan ACL di `server/mosquitto_acl.txt`:
   ```powershell
   $env:MQTT_NODE_PASSWORD = Read-Host "Password akun ama_node"
   $env:MQTT_OPERATOR_PASSWORD = Read-Host "Password akun ama_operator"
   $env:MQTT_GUEST_PASSWORD = Read-Host "Password akun guest_user"
   ```
3. Buat sertifikat dengan memasukkan alamat IPv4 laptop broker agar alamat tersebut tercantum di sertifikat TLS. Ganti contoh IP berikut dengan alamat dari `ipconfig`:
   ```powershell
   python server\setup_server.py --ip 192.168.1.100
   ```
   Skrip membuat sertifikat, `server/passwd.txt`, dan `server/mosquitto_project.conf`. File password dan private key bersifat lokal—jangan commit.
4. Jalankan broker:
   ```powershell
   & "C:\Program Files\mosquitto\mosquitto.exe" -v -c server\mosquitto_project.conf
   ```
   Jika `mosquitto.exe` ada di `PATH`, jalankan `mosquitto -v -c server\mosquitto_project.conf`.
5. Untuk koneksi dari ESP32, izinkan Mosquitto pada Windows Firewall hanya di jaringan **Private**. Jangan port-forward broker ke internet. Port `1883` hanya untuk pengujian MQTT tanpa TLS; gunakan `8883` untuk mode TLS.

## Prosedur C — Konfigurasi dan upload ke ESP32

1. Rangkai komponen mengikuti diagram di atas. Pastikan sambungan `GND` bersama dan jangan menyalakan rangkaian sebelum wiring diperiksa.
2. Buka `firmware/include/config.h`, lalu pada bagian konfigurasi hardware isi:
   - `WIFI_SSID` dan `WIFI_PASSWORD` dengan jaringan Wi-Fi ESP32.
   - `MQTT_HOST` dengan IPv4 broker yang sama dengan IP pada perintah setup sertifikat.
   - `MQTT_USER` dan `MQTT_PASSWORD` dengan akun yang dibuat untuk node pada broker.
   - `OTA_USERNAME` dan `OTA_PASSWORD` dengan kredensial OTA yang unik.
3. Untuk TLS, buka `server/certs/root_ca_snippet.h`. Salin isi sertifikat di antara `BEGIN CERTIFICATE` dan `END CERTIFICATE` ke dalam string `ROOT_CA` di `firmware/include/config.h`; pertahankan deklarasi `ROOT_CA` yang sudah ada. Pastikan `MQTT_HOST` cocok dengan alamat yang tercantum di sertifikat.
4. Hubungkan ESP32 lewat USB dan pilih port serial yang benar. Dari terminal di root `PROJECT`, masuk ke folder `firmware`, lalu build dan upload mode TLS:
   ```powershell
   cd firmware
   pio run -e esp32_hw_tls -t upload
   ```
   Untuk pengujian plain MQTT saja, gunakan `pio run -e esp32_hw_plain -t upload`.
5. Buka Serial Monitor pada baud `115200`:
   ```powershell
   pio device monitor -b 115200
   ```
   Pastikan serial menunjukkan koneksi Wi-Fi dan MQTT berhasil.

## Prosedur D — Pengujian dasar

Kirim perintah melalui Serial Monitor (akhiri dengan Enter):

| Perintah | Hasil yang diharapkan |
|---|---|
| `STATUS` | Menampilkan status Wi-Fi/MQTT, IP, jumlah data tersimpan, dan informasi node. |
| `PING` | Broker mengirim ACK `PONG`. |
| `LED=1` / `LED=0` | LED pada `GPIO25` menyala/padam. |
| `LED=AUTO` | Mengembalikan kendali LED ke mode otomatis. |
| `INTERVAL=1000` | Mengatur interval sampling menjadi 1000 ms. |
| `FAULT_NET=1` lalu `FAULT_NET=0` | Menguji buffering saat jaringan terputus dan pengiriman ulang setelah pulih. |
| `FLUSH` | Meminta node mencoba mengirim data buffer. |

Untuk prosedur pengujian lanjutan, fault injection, pengukuran kinerja, dan pencatatan hasil, lihat [docs/PROSEDUR_PENGUJIAN_LAPORAN.md](docs/PROSEDUR_PENGUJIAN_LAPORAN.md). Panduan terpisah tersedia di [firmware/README.md](firmware/README.md) dan [server/README.md](server/README.md).

Untuk menjalankan pengujian otomatis dari PowerShell baru, isi kembali environment variable password broker seperti pada Prosedur B, lalu jalankan:

```powershell
python scripts\test_security_suite.py
python scripts\test_packet_integrity.py
```

Dashboard dapat dijalankan di terminal lain dengan password operator yang sama:

```powershell
$env:MQTT_OPERATOR_PASSWORD = Read-Host "Password akun ama_operator"
python scripts\web_dashboard.py --host 127.0.0.1 --port 8883 --tls --cafile server\certs\ca.crt --username ama_operator
```

Buka `http://127.0.0.1:8050` di browser. Jika broker berada di komputer lain, ganti `--host` dengan alamat IPv4 broker.

## Keamanan sebelum commit atau push

- Jangan commit password Wi-Fi, MQTT, OTA, file `server/passwd.txt`, atau private key.
- Ganti placeholder hanya di konfigurasi lokal; periksa isi file sebelum melakukan commit.
- Jangan gunakan kredensial contoh untuk broker yang dapat diakses dari jaringan publik.
