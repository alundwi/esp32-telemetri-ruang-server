# Setup Broker Mosquitto TLS & Topic ACL

Folder ini berisi konfigurasi broker Mosquitto lokal dengan autentikasi username/password, Topic ACL (`mosquitto_acl.txt`), dan dua listener:
- Port `1883` (Plain MQTT — untuk pembanding Wireshark & overhead Poin 9)
- Port `8883` (MQTT over TLS — target utama proyek)

## 1. Generate Sertifikat & File Konfigurasi

Jalankan semua perintah dari root folder `PROJECT`. Jika Mosquitto berada di laptop yang sama dengan ESP32, cari IPv4 laptop dengan `ipconfig`; gunakan alamat itu saat membuat sertifikat agar masuk ke SAN `server.crt`.

Sebelum menjalankan skrip, isi tiga environment variable berikut dengan password unik. Password tidak disimpan di source code. Username broker sudah ditetapkan dan harus sesuai dengan aturan pada `mosquitto_acl.txt`:

```powershell
$env:MQTT_NODE_PASSWORD = Read-Host "Password akun ama_node"
$env:MQTT_OPERATOR_PASSWORD = Read-Host "Password akun ama_operator"
$env:MQTT_GUEST_PASSWORD = Read-Host "Password akun guest_user"
```

Skrip menolak membuat konfigurasi jika salah satu variable belum diisi. Username broker:
- `ama_node` → *write* `pens/ama/resilient/SERVER01/{telemetry,status,ack}`, *read* `.../command`
- `ama_operator` → *readwrite* `pens/ama/#`
- `guest_user` → *read* `pens/ama/public/#` (ditolak pada topik `SERVER01`)

File password hasil generate disimpan di `passwd.txt` dan tidak perlu di-commit.

Buat sertifikat dan konfigurasi broker. Ganti contoh IP dengan IPv4 laptop broker; untuk setup lokal tanpa hardware, opsi `--ip` dapat dihilangkan:

```powershell
python server\setup_server.py --ip 192.168.1.100
```

## 2. Menjalankan Broker Mosquitto Lokal

```powershell
"C:\Program Files\mosquitto\mosquitto.exe" -v -c server\mosquitto_project.conf
```

> **Catatan Windows:** Jika muncul error *port 1883 sudah dipakai* (`Only one usage of each socket address`), berarti service bawaan Mosquitto Windows sedang berjalan di latar belakang. Hentikan dulu lewat Command Prompt / PowerShell Administrator:
> ```powershell
> net stop mosquitto
> ```
> lalu jalankan ulang perintah di atas.

*(Jika muncul Windows Firewall saat menguji dari ESP32 fisik, izinkan hanya pada jaringan **Private**).*

## 3. Capture Wireshark (Port 1883 vs 8883)

1. Untuk uji di laptop tanpa hardware (`127.0.0.1`), pilih interface **Adapter for loopback traffic capture** di Wireshark.
2. Gunakan display filter:
   ```text
   tcp.port == 1883 || tcp.port == 8883
   ```
3. Simpan hasil capture di `PROJECT/captures/` sebagai bukti perbedaan payload plain text (`1883`) vs ciphertext `Application Data` (`8883`).

## 4. Konfigurasi Firmware ESP32 untuk Hardware

Pada `firmware\include\config.h` atau `arduino_ide\ServerNode\config.h`, isi `MQTT_HOST` dengan hostname atau alamat IP broker yang akan dipakai. Isi `MQTT_USER` dan `MQTT_PASSWORD` dengan akun yang sudah dibuat pada broker. Nilai-nilai tersebut harus cocok dengan konfigurasi Mosquitto dan ACL.

Untuk mode TLS, buka `server\certs\root_ca_snippet.h` lalu salin sertifikat Root CA ke variabel `ROOT_CA` di konfigurasi firmware. Jangan commit password atau private key.
