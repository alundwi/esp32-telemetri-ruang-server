#pragma once

#include <Arduino.h>

#ifndef USE_WOKWI_SIM
#define USE_WOKWI_SIM 1
#endif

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
static const int POT_PIN = 34;     // ADC1 input (simulasi suhu ruang server)
static const int BUTTON_PIN = 27;  // INPUT_PULLUP (simulasi sensor pintu)
static const int LED_PIN = 25;     // Output indikator bahaya / aktuator

#if USE_WOKWI_SIM
// Konfigurasi default untuk simulasi Wokwi (Wi-Fi virtual Wokwi-GUEST -> broker publik).
// Jika memakai Wokwi Private Gateway untuk menyambung ke Mosquitto lokal laptop,
// ganti MQTT_HOST ke IP host gateway dan isi MQTT_USER / MQTT_PASSWORD sesuai ACL.
static const char *WIFI_SSID = "Wokwi-GUEST";
static const char *WIFI_PASSWORD = "";
static const char *MQTT_HOST = "test.mosquitto.org";
static const uint16_t MQTT_PORT = USE_MQTT_TLS ? 8883 : 1883;
static const char *MQTT_USER = "";
static const char *MQTT_PASSWORD = "";
#else
// Isi dengan SSID dan password Wi-Fi yang digunakan ESP32.
static const char *WIFI_SSID = "GANTI_NAMA_WIFI";
static const char *WIFI_PASSWORD = "GANTI_PASSWORD_WIFI";
// Isi dengan hostname atau alamat IP broker MQTT yang akan digunakan.
// Username dan password harus cocok dengan akun yang dikonfigurasi pada broker.
static const char *MQTT_HOST = "GANTI_HOSTNAME_ATAU_IP_BROKER";
static const uint16_t MQTT_PORT = USE_MQTT_TLS ? 8883 : 1883;
static const char *MQTT_USER = "GANTI_USERNAME_MQTT";
static const char *MQTT_PASSWORD = "GANTI_PASSWORD_MQTT";
#endif

// Konfigurasi Web OTA (HTTP Basic Auth)
static const char *OTA_HOSTNAME = "ama-ruangserver";
static const char *OTA_USERNAME = "GANTI_USERNAME_OTA";
static const char *OTA_PASSWORD = "GANTI_PASSWORD_OTA_YANG_KUAT";

// Sertifikat Root CA Broker MQTT dalam format PEM.
// PENTING: Jangan pernah memanggil secureClient.setInsecure() pada sistem produksi.
static const char ROOT_CA[] PROGMEM = R"EOF(
-----BEGIN CERTIFICATE-----
GANTI_DENGAN_SERTIFIKAT_CA_BROKER_YANG_VALID
-----END CERTIFICATE-----
)EOF";
