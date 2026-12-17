#pragma once

#include <Arduino.h>

#ifndef USE_MQTT_TLS
#define USE_MQTT_TLS 0
#endif

#ifndef ENABLE_WEB_OTA
#define ENABLE_WEB_OTA 1
#endif

#ifndef FIRMWARE_VERSION
#define FIRMWARE_VERSION "1.0.0"
#endif

// Identitas node & pin hardware (sesuai Gambar 1 proyek & Gambar 3.1/6.1 buku praktikum)
static const char NODE_ID[] = "SERVER01";
static const int POT_PIN = 34;     // ADC1 input (suhu ruang server)
static const int BUTTON_PIN = 27;  // INPUT_PULLUP (simulasi sensor pintu)
static const int LED_PIN = 25;     // Output indikator bahaya / aktuator

// Isi dengan SSID dan password Wi-Fi yang digunakan ESP32.
static const char *WIFI_SSID = "GANTI_NAMA_WIFI";
static const char *WIFI_PASSWORD = "GANTI_PASSWORD_WIFI";
// Isi dengan hostname atau alamat IP broker MQTT yang akan digunakan.
// Username dan password harus cocok dengan akun yang dikonfigurasi pada broker.
static const char *MQTT_HOST = "GANTI_HOSTNAME_ATAU_IP_BROKER";
static const uint16_t MQTT_PORT = USE_MQTT_TLS ? 8883 : 1883;
static const char *MQTT_USER = "GANTI_USERNAME_MQTT";
static const char *MQTT_PASSWORD = "GANTI_PASSWORD_MQTT";
// Konfigurasi Web OTA (HTTP Basic Auth)
static const char *OTA_HOSTNAME = "ama-ruangserver";
static const char *OTA_USERNAME = "GANTI_USERNAME_OTA";
static const char *OTA_PASSWORD = "GANTI_PASSWORD_OTA_YANG_KUAT";

// Sertifikat Root CA Broker MQTT dalam format PEM.
// PENTING: Jangan pernah memanggil secureClient.setInsecure() pada sistem produksi.
static const char ROOT_CA[] PROGMEM = R"EOF(
-----BEGIN CERTIFICATE-----
MIIDdjCCAl6gAwIBAgIUI0WmetvbW3qHJCS162x262OZqTgwDQYJKoZIhvcNAQEL
BQAwUzELMAkGA1UEBhMCSUQxIzAhBgNVBAoMGlBFTlMgVGVrbmlrIFRlbGVrb211
bmlrYXNpMR8wHQYDVQQDDBZBTUEtUnVhbmdTZXJ2ZXItUm9vdENBMB4XDTI2MTIw
OTAyMzY0MVoXDTI3MTIwOTAyNDE0MVowUzELMAkGA1UEBhMCSUQxIzAhBgNVBAoM
GlBFTlMgVGVrbmlrIFRlbGVrb211bmlrYXNpMR8wHQYDVQQDDBZBTUEtUnVhbmdT
ZXJ2ZXItUm9vdENBMIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8AMIIBCgKCAQEAzKo1
ziIcomFyar8ipX8zYJST2k5YkW4jcLgTGaMhrEsGhWHPD5tpYGT8ZdXXibXpkkCD
SzaV5e0Mi7jRXu5Nl9gu6V4H0gRQycd5eikxU5Dq6zpCuf+Skls2lVjiUvAXM+aA
yP/55/SuZiOf9lzpk07AGWXaHlHBTjgxq5Yj8ficz7Mqtc3aBF1BTd36hrOJ5sXy
bvGODG8nfoV9mcwNhYZxqrlXCTEWok0/Xil/RbFe2qJATE5qCF64g2ouvYNkpXjN
KiyPe4XIgNreJkBKG/GRQ+gSXl7N+PORHs/ZaZDwKDajSBAm+yMrUNbyaPDQGIC9
p79bURBEN7L5oqxo6QIDAQABo0IwQDAPBgNVHRMBAf8EBTADAQH/MA4GA1UdDwEB
/wQEAwIBhjAdBgNVHQ4EFgQUgWb6+cefTmhanj6bm914WnYOMg0wDQYJKoZIhvcN
AQELBQADggEBAI30xDEeXL6Y7kIO2KBjOrTAx0HgN4Fxio9XXxXZeP7RADVqr4JA
BWBs7CKIZuftkzL594oLNCZzpzFffhruSlN9oofQwrsxaLGzWpgpcv7MzYiOWqU8
PyoJA5pUqPn5jzHl2DtUgoztXht8fprHU20TltXhouhqBafqXCpeiJ3F/R6CZboi
u1OV4jo+b9c+D48otpi8fWr1efgVZSyh7YRaDWxW89ktowVIiTH2wqs/H8ql8t4G
rHmmpwV7jH6U+0BHT86hf2ylq7ZQsxJPgMAT1a8VFxfR5CAzGecfrn3SwJK4Hfh6
JhspyzcKaQRAhNQi/V0XVSGkgq5mFGlzO2w=
-----END CERTIFICATE-----
)EOF";
