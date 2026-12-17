// ===== PENGATURAN ARDUINO IDE (hardware ESP32 fisik) =====
// Ubah di sini, lalu Upload ulang.
#define USE_MQTT_TLS 1       // 0 = Plain port 1883 (uji awal) | 1 = TLS port 8883 (isi ROOT_CA di config.h)
#define ENABLE_WEB_OTA 1
#define FIRMWARE_VERSION "1.0.1-tls"
// =========================================================================
/*
 * Proyek: Node Telemetri Ruang Server Terenkripsi (TLS), Topic ACL,
 *         Store-and-Forward (LittleFS), Exponential Backoff, dan Web OTA
 * Menggabungkan fitur dari:
 * - M4_03_mqtt_node.ino (MQTT topic hierarchy, Last Will, retained status, ACK)
 * - M6_01_resilient_mqtt.ino (Non-blocking backoff, Preferences, LittleFS buffer)
 * - M6_02_mqtt_tls_template.ino (WiFiClientSecure & validasi ROOT_CA)
 * - M6_03_ota_web_update.ino (Web OTA dengan HTTP Basic Auth & mDNS)
 */

#include <Arduino.h>
#include <LittleFS.h>
#include <Preferences.h>
#include <PubSubClient.h>
#include <WiFi.h>
#include <stdlib.h>
#include <string.h>

#if USE_MQTT_TLS
#include <WiFiClientSecure.h>
#endif

#if ENABLE_WEB_OTA
#include <ESPmDNS.h>
#include <Update.h>
#include <WebServer.h>
#endif

#include "config.h"

namespace {

const char *BUFFER_FILE = "/telemetry.log";
const char *TEMP_FILE = "/telemetry.tmp";
const size_t MAX_BUFFER_BYTES = 64 * 1024;
const uint32_t HEALTH_INTERVAL_MS = 10000;
const uint32_t BACKOFF_INITIAL_MS = 1000;
const uint32_t BACKOFF_MAX_MS = 30000;
const float TEMP_WARN_C = 32.0f;
const float TEMP_ALARM_C = 38.0f;

#if USE_MQTT_TLS
WiFiClientSecure networkClient;
#else
WiFiClient networkClient;
#endif

PubSubClient mqttClient(networkClient);
Preferences preferences;

#if ENABLE_WEB_OTA
WebServer otaServer(80);
bool otaStarted = false;

const char OTA_PAGE[] PROGMEM = R"HTML(
<!doctype html><html><head><meta name="viewport" content="width=device-width,initial-scale=1">
<title>AMA OTA</title><style>body{font-family:Calibri,Arial;max-width:680px;margin:50px auto;padding:20px}
.card{border:1px solid #d7ddd9;border-radius:10px;padding:24px}button{background:#0b5d3b;color:white;border:0;
padding:12px 20px;border-radius:6px;cursor:pointer}input{margin:8px 0;padding:10px;width:100%;box-sizing:border-box}</style></head>
<body><div class="card"><h1>ESP32 Firmware Update</h1><p>Pilih file .bin hasil Export Compiled Binary (Arduino IDE).</p>
<form method="POST" action="/update" enctype="multipart/form-data">
<input type="file" name="firmware" accept=".bin" required><button type="submit">Upload firmware</button></form></div></body></html>
)HTML";
#endif

char topicTelemetry[96];
char topicStatus[96];
char topicCommand[96];
char topicAck[96];

uint32_t sequenceNumber = 0;
uint32_t sampleIntervalMs = 2000;
uint32_t lastSampleMs = 0;
uint32_t lastHealthMs = 0;
uint32_t nextWiFiAttemptMs = 0;
uint32_t nextMqttAttemptMs = 0;
uint32_t wifiBackoffMs = BACKOFF_INITIAL_MS;
uint32_t mqttBackoffMs = BACKOFF_INITIAL_MS;
uint32_t bufferedMessages = 0;
uint32_t droppedMessages = 0;
uint32_t bootCount = 0;

bool littleFsReady = false;
bool faultNetActive = false;
bool ledManual = false;  // true = LED dikunci oleh perintah LED=1/0; false = otomatis (tombol/suhu)
bool wifiWasConnected = false;
uint32_t wifiLostAtMs = 0;
uint32_t mqttLostAtMs = 0;
uint32_t nextFlushAttemptMs = 0;

float lastTempC = 0.0f;
int lastPotAdc = 0;
int lastDoor = 0;
int lastLed = 0;

String serialInputLine;

void buildTopics() {
    snprintf(topicTelemetry, sizeof(topicTelemetry), "pens/ama/resilient/%s/telemetry", NODE_ID);
    snprintf(topicStatus, sizeof(topicStatus), "pens/ama/resilient/%s/status", NODE_ID);
    snprintf(topicCommand, sizeof(topicCommand), "pens/ama/resilient/%s/command", NODE_ID);
    snprintf(topicAck, sizeof(topicAck), "pens/ama/resilient/%s/ack", NODE_ID);
}

void scheduleWiFiRetry() {
    nextWiFiAttemptMs = millis() + wifiBackoffMs;
    wifiBackoffMs = wifiBackoffMs >= (BACKOFF_MAX_MS / 2) ? BACKOFF_MAX_MS : wifiBackoffMs * 2;
}

void scheduleMqttRetry() {
    nextMqttAttemptMs = millis() + mqttBackoffMs;
    mqttBackoffMs = mqttBackoffMs >= (BACKOFF_MAX_MS / 2) ? BACKOFF_MAX_MS : mqttBackoffMs * 2;
}

void attemptWiFi() {
    if (faultNetActive || WiFi.status() == WL_CONNECTED || millis() < nextWiFiAttemptMs) {
        return;
    }
    Serial.printf("STATE Wi-Fi connecting (next_backoff=%lu ms)\r\n",
                  static_cast<unsigned long>(wifiBackoffMs));
    WiFi.mode(WIFI_STA);
    WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
    scheduleWiFiRetry();
}

void publishAck(const char *command, const char *status) {
    char payload[240];
    snprintf(payload, sizeof(payload),
             "{\"node\":\"%s\",\"command\":\"%s\",\"status\":\"%s\","
             "\"uptime_ms\":%lu,\"buffered\":%lu,\"version\":\"%s\"}",
             NODE_ID,
             command,
             status,
             static_cast<unsigned long>(millis()),
             static_cast<unsigned long>(bufferedMessages),
             FIRMWARE_VERSION);
    Serial.print(F("ACK "));
    Serial.println(payload);
    if (mqttClient.connected()) {
        mqttClient.publish(topicAck, payload, false);
    }
}

void handleCommandText(const char *command) {
    if (strcmp(command, "LED=AUTO") == 0) {
        ledManual = false;
        publishAck(command, "OK");
        return;
    }
    if (strcmp(command, "LED=1") == 0) {
        ledManual = true;
        digitalWrite(LED_PIN, HIGH);
        publishAck(command, "OK");
        return;
    }
    if (strcmp(command, "LED=0") == 0) {
        ledManual = true;
        digitalWrite(LED_PIN, LOW);
        publishAck(command, "OK");
        return;
    }
    if (strncmp(command, "INTERVAL=", 9) == 0) {
        char *endPtr = nullptr;
        const unsigned long requested = strtoul(command + 9, &endPtr, 10);
        if (endPtr != (command + 9) && *endPtr == '\0' && requested >= 500 && requested <= 60000) {
            sampleIntervalMs = static_cast<uint32_t>(requested);
            preferences.putUInt("interval", sampleIntervalMs);
            publishAck(command, "OK");
        } else {
            publishAck(command, "OUT_OF_RANGE");
        }
        return;
    }
    if (strcmp(command, "PING") == 0) {
        publishAck(command, "PONG");
        return;
    }
    if (strcmp(command, "FLUSH") == 0) {
        publishAck(command, "ACCEPTED");
        nextMqttAttemptMs = 0;
        return;
    }
    publishAck(command, "UNKNOWN_COMMAND");
}

void mqttCallback(char *topic, byte *payload, unsigned int length) {
    char command[96];
    const unsigned int copyLength = length < sizeof(command) - 1 ? length : sizeof(command) - 1;
    memcpy(command, payload, copyLength);
    command[copyLength] = '\0';

    Serial.print(F("MQTT command topic="));
    Serial.print(topic);
    Serial.print(F(" payload="));
    Serial.println(command);

    handleCommandText(command);
}

bool attemptMqtt() {
    if (WiFi.status() != WL_CONNECTED || mqttClient.connected() ||
        millis() < nextMqttAttemptMs) {
        return mqttClient.connected();
    }

    Serial.printf("STATE MQTT connecting host=%s port=%u tls=%d (backoff=%lu ms)\r\n",
                  MQTT_HOST, MQTT_PORT, USE_MQTT_TLS, static_cast<unsigned long>(mqttBackoffMs));

    if (faultNetActive) {
        if (mqttLostAtMs == 0) {
            mqttLostAtMs = millis();
        }
        Serial.println(F("STATE MQTT failed code=-2 (simulated_fault)"));
        scheduleMqttRetry();
        return false;
    }

    char clientId[72];
    snprintf(clientId, sizeof(clientId), "ama-%s-%06llX", NODE_ID,
             static_cast<unsigned long long>(ESP.getEfuseMac() & 0xFFFFFFULL));

#if USE_MQTT_TLS
    networkClient.setCACert(ROOT_CA);
#endif

    bool connected = false;
    if (strlen(MQTT_USER) > 0) {
        connected = mqttClient.connect(
            clientId,
            MQTT_USER,
            MQTT_PASSWORD,
            topicStatus,
            0,
            true,
            "offline");
    } else {
        connected = mqttClient.connect(
            clientId,
            topicStatus,
            0,
            true,
            "offline");
    }

    if (connected) {
        mqttBackoffMs = BACKOFF_INITIAL_MS;
        mqttClient.subscribe(topicCommand, 1);
        mqttClient.publish(topicStatus, "online", true);
        if (mqttLostAtMs != 0) {
            Serial.printf("STATE MQTT online (recovery_ms=%lu)\r\n",
                          static_cast<unsigned long>(millis() - mqttLostAtMs));
            mqttLostAtMs = 0;
        } else {
            Serial.println(F("STATE MQTT online"));
        }
    } else {
        if (mqttLostAtMs == 0) {
            mqttLostAtMs = millis();
        }
        Serial.print(F("STATE MQTT failed code="));
        Serial.println(mqttClient.state());
        scheduleMqttRetry();
    }
    return connected;
}

String makeTelemetryJson() {
    sequenceNumber++;
    const int potAdc = analogRead(POT_PIN);
    const float tempC = 15.0f + (static_cast<float>(potAdc) / 4095.0f) * 30.0f;
    const int door = digitalRead(BUTTON_PIN) == LOW ? 1 : 0;
    const int led = digitalRead(LED_PIN) == HIGH ? 1 : 0;
    const long rssi = (WiFi.status() == WL_CONNECTED) ? static_cast<long>(WiFi.RSSI()) : -127L;

    lastTempC = tempC;
    lastPotAdc = potAdc;
    lastDoor = door;
    lastLed = led;

    const char *telemetryStatus = "OK";
    if (tempC >= TEMP_ALARM_C || door == 1) {
        telemetryStatus = "ALARM";
    } else if (tempC >= TEMP_WARN_C) {
        telemetryStatus = "WARN";
    }

    char errBuf[64] = "";
    auto appendErr = [&](const char *code) {
        if (errBuf[0] != '\0') {
            strncat(errBuf, "|", sizeof(errBuf) - strlen(errBuf) - 1);
        }
        strncat(errBuf, code, sizeof(errBuf) - strlen(errBuf) - 1);
    };
    if (!littleFsReady) appendErr("FS_ERR");
    if (tempC >= TEMP_ALARM_C) appendErr("OVER_TEMP");
    if (door == 1) appendErr("DOOR_OPEN");
    if (!mqttClient.connected()) appendErr("NET_OFFLINE");
    if (errBuf[0] == '\0') {
        snprintf(errBuf, sizeof(errBuf), "NONE");
    }

    char payload[384];
    snprintf(payload, sizeof(payload),
             "{\"node\":\"%s\",\"seq\":%lu,\"uptime_ms\":%lu,"
             "\"boot_count\":%lu,\"pot_adc\":%d,\"temp_c\":%.2f,"
             "\"door\":%d,\"led\":%d,\"rssi\":%ld,\"free_heap\":%u,"
             "\"status\":\"%s\",\"err\":\"%s\"}",
             NODE_ID,
             static_cast<unsigned long>(sequenceNumber),
             static_cast<unsigned long>(millis()),
             static_cast<unsigned long>(bootCount),
             potAdc,
             tempC,
             door,
             led,
             rssi,
             ESP.getFreeHeap(),
             telemetryStatus,
             errBuf);
    return String(payload);
}

void rotateBufferIfNeeded() {
    if (!littleFsReady || bufferedMessages == 0) return;
    File file = LittleFS.open(BUFFER_FILE, FILE_READ);
    const size_t size = file ? file.size() : 0;
    if (file) file.close();
    if (size <= MAX_BUFFER_BYTES) return;

    File source = LittleFS.open(BUFFER_FILE, FILE_READ);
    File temp = LittleFS.open(TEMP_FILE, FILE_WRITE);
    if (!source || !temp) {
        if (source) source.close();
        if (temp) temp.close();
        return;
    }

    source.seek(size / 2);
    source.readStringUntil('\n');
    while (source.available()) {
        temp.write(source.read());
    }
    source.close();
    temp.close();
    LittleFS.remove(BUFFER_FILE);
    LittleFS.rename(TEMP_FILE, BUFFER_FILE);
    droppedMessages++;
    Serial.printf("BUFFER rotated; dropped_events=%lu\r\n",
                  static_cast<unsigned long>(droppedMessages));
}

bool bufferFileExists() {
    if (!littleFsReady) return false;
    File root = LittleFS.open("/");
    if (!root || !root.isDirectory()) {
        if (root) root.close();
        return false;
    }
    bool found = false;
    File entry = root.openNextFile();
    while (entry) {
        const char *name = entry.name();
        if (name != nullptr &&
            (strcmp(name, "telemetry.log") == 0 || strcmp(name, "/telemetry.log") == 0)) {
            found = true;
            entry.close();
            break;
        }
        entry.close();
        entry = root.openNextFile();
    }
    root.close();
    return found;
}

uint32_t countBufferedLines() {
    if (!bufferFileExists()) return 0;
    File file = LittleFS.open(BUFFER_FILE, FILE_READ);
    if (!file) return 0;
    uint32_t count = 0;
    while (file.available()) {
        if (file.read() == '\n') count++;
    }
    file.close();
    return count;
}

void appendToBuffer(const String &payload) {
    if (!littleFsReady) {
        droppedMessages++;
        Serial.println(F("BUFFER unavailable; dropped"));
        return;
    }
    rotateBufferIfNeeded();
    File file = LittleFS.open(BUFFER_FILE, FILE_APPEND);
    if (!file) {
        droppedMessages++;
        Serial.println(F("BUFFER open failed"));
        return;
    }
    file.println(payload);
    file.close();
    bufferedMessages++;
    Serial.printf("BUFFER stored seq=%lu total_buffered=%lu\r\n",
                  static_cast<unsigned long>(sequenceNumber),
                  static_cast<unsigned long>(bufferedMessages));
}

bool publishOrBuffer(const String &payload) {
    if (!faultNetActive && mqttClient.connected() &&
        mqttClient.publish(topicTelemetry, payload.c_str(), false)) {
        Serial.printf("PUBLISH live seq=%lu adc=%d temp=%.1fC door=%d led=%d\r\n",
                      static_cast<unsigned long>(sequenceNumber),
                      lastPotAdc,
                      lastTempC,
                      lastDoor,
                      lastLed);
        return true;
    }
    appendToBuffer(payload);
    return false;
}

void flushBuffer() {
    if (bufferedMessages == 0 || faultNetActive || !littleFsReady ||
        !mqttClient.connected() || millis() < nextFlushAttemptMs) {
        return;
    }

    File source = LittleFS.open(BUFFER_FILE, FILE_READ);
    if (!source) {
        bufferedMessages = 0;
        return;
    }
    File remaining = LittleFS.open(TEMP_FILE, FILE_WRITE);
    if (!remaining) {
        source.close();
        return;
    }

    const uint32_t flushStartMs = millis();
    bool publishFailed = false;
    uint32_t sentCount = 0;
    uint32_t remainingCount = 0;

    while (source.available()) {
        String line = source.readStringUntil('\n');
        line.trim();
        if (line.length() == 0) continue;

        if (!publishFailed && mqttClient.publish(topicTelemetry, line.c_str(), false)) {
            sentCount++;
            mqttClient.loop();
            delay(20);
        } else {
            publishFailed = true;
            remaining.println(line);
            remainingCount++;
        }
    }

    source.close();
    remaining.close();
    LittleFS.remove(BUFFER_FILE);

    if (remainingCount > 0) {
        LittleFS.rename(TEMP_FILE, BUFFER_FILE);
        bufferedMessages = remainingCount;
        nextFlushAttemptMs = millis() + 1000;
    } else {
        LittleFS.remove(TEMP_FILE);
        bufferedMessages = 0;
    }

    if (sentCount > 0) {
        Serial.printf("BUFFER flushed count=%lu duration_ms=%lu remaining=%lu\r\n",
                      static_cast<unsigned long>(sentCount),
                      static_cast<unsigned long>(millis() - flushStartMs),
                      static_cast<unsigned long>(bufferedMessages));
    }
}

void publishHealth() {
    if (faultNetActive || !mqttClient.connected()) return;
    char payload[320];
    snprintf(payload, sizeof(payload),
             "{\"node\":\"%s\",\"state\":\"online\",\"uptime_ms\":%lu,"
             "\"boot_count\":%lu,\"buffered\":%lu,\"dropped\":%lu,"
             "\"sample_interval_ms\":%lu,\"rssi\":%ld,\"tls\":%d,\"version\":\"%s\"}",
             NODE_ID,
             static_cast<unsigned long>(millis()),
             static_cast<unsigned long>(bootCount),
             static_cast<unsigned long>(bufferedMessages),
             static_cast<unsigned long>(droppedMessages),
             static_cast<unsigned long>(sampleIntervalMs),
             static_cast<long>(WiFi.RSSI()),
             USE_MQTT_TLS,
             FIRMWARE_VERSION);
    mqttClient.publish(topicStatus, payload, true);
}

#if ENABLE_WEB_OTA
void startOtaServerIfReady() {
    if (otaStarted || WiFi.status() != WL_CONNECTED) {
        return;
    }

    if (MDNS.begin(OTA_HOSTNAME)) {
        MDNS.addService("http", "tcp", 80);
        Serial.printf("OTA mDNS: http://%s.local/\r\n", OTA_HOSTNAME);
    }

    otaServer.on("/", HTTP_GET, []() {
        if (!otaServer.authenticate(OTA_USERNAME, OTA_PASSWORD)) {
            otaServer.requestAuthentication();
            return;
        }
        otaServer.send(200, "text/html", OTA_PAGE);
    });

    otaServer.on(
        "/update",
        HTTP_POST,
        []() {
            if (!otaServer.authenticate(OTA_USERNAME, OTA_PASSWORD)) {
                otaServer.requestAuthentication();
                return;
            }
            const bool success = !Update.hasError();
            otaServer.sendHeader("Connection", "close");
            otaServer.send(success ? 200 : 500, "text/plain",
                           success ? "UPDATE OK; ESP32 akan restart" : "UPDATE FAILED");
            delay(500);
            if (success) ESP.restart();
        },
        []() {
            if (!otaServer.authenticate(OTA_USERNAME, OTA_PASSWORD)) {
                return;
            }
            HTTPUpload &upload = otaServer.upload();
            if (upload.status == UPLOAD_FILE_START) {
                Serial.printf("OTA start: %s\r\n", upload.filename.c_str());
                digitalWrite(LED_PIN, HIGH);
                if (!Update.begin(UPDATE_SIZE_UNKNOWN)) {
                    Update.printError(Serial);
                }
            } else if (upload.status == UPLOAD_FILE_WRITE) {
                if (Update.write(upload.buf, upload.currentSize) != upload.currentSize) {
                    Update.printError(Serial);
                }
            } else if (upload.status == UPLOAD_FILE_END) {
                if (Update.end(true)) {
                    Serial.printf("OTA selesai: %u byte\r\n", upload.totalSize);
                } else {
                    Update.printError(Serial);
                }
                digitalWrite(LED_PIN, LOW);
            } else if (upload.status == UPLOAD_FILE_ABORTED) {
                Update.abort();
                digitalWrite(LED_PIN, LOW);
                Serial.println(F("OTA dibatalkan"));
            }
        });

    otaServer.onNotFound([]() { otaServer.send(404, "text/plain", "Not found"); });
    otaServer.begin();
    otaStarted = true;
    Serial.print(F("OTA URL: http://"));
    Serial.print(WiFi.localIP());
    Serial.println('/');
}
#endif

void printStatusSummary() {
    Serial.printf(
        "STATUS version=%s wifi=%s ip=%s rssi=%ld mqtt=%s fault_net=%d "
        "boot_count=%lu interval_ms=%lu buffered=%lu dropped=%lu heap=%u\r\n",
        FIRMWARE_VERSION,
        WiFi.status() == WL_CONNECTED ? "CONNECTED" : "DISCONNECTED",
        WiFi.status() == WL_CONNECTED ? WiFi.localIP().toString().c_str() : "0.0.0.0",
        WiFi.status() == WL_CONNECTED ? static_cast<long>(WiFi.RSSI()) : -127L,
        mqttClient.connected() ? "ONLINE" : "OFFLINE",
        faultNetActive ? 1 : 0,
        static_cast<unsigned long>(bootCount),
        static_cast<unsigned long>(sampleIntervalMs),
        static_cast<unsigned long>(bufferedMessages),
        static_cast<unsigned long>(droppedMessages),
        ESP.getFreeHeap());
}

void processSerialCommand(String cmd) {
    cmd.trim();
    if (cmd.length() == 0) return;

    if (cmd == "FAULT_NET=1") {
        faultNetActive = true;
        if (mqttClient.connected()) {
            mqttClient.disconnect();
        }
        mqttLostAtMs = millis();
        mqttBackoffMs = BACKOFF_INITIAL_MS;
        nextMqttAttemptMs = 0;
        Serial.println(F("FAULT_INJECT: jaringan diputus secara simulasi (backoff & buffering aktif)"));
        return;
    }
    if (cmd == "FAULT_NET=0") {
        faultNetActive = false;
        nextWiFiAttemptMs = 0;
        nextMqttAttemptMs = 0;
        Serial.println(F("FAULT_INJECT: jaringan dipulihkan; menunggu reconnect & flush"));
        return;
    }
    if (cmd == "STATUS") {
        printStatusSummary();
        return;
    }
    if (cmd == "REBOOT") {
        Serial.println(F("SYSTEM: melakukan ESP.restart()"));
        delay(100);
        ESP.restart();
        return;
    }

    handleCommandText(cmd.c_str());
}

void readSerialConsole() {
    while (Serial.available() > 0) {
        const char c = static_cast<char>(Serial.read());
        if (c == '\r' || c == '\n' || c == ';') {
            if (serialInputLine.length() > 0) {
                Serial.print(F("\r\n"));
                processSerialCommand(serialInputLine);
                serialInputLine = "";
            }
        } else if (static_cast<uint8_t>(c) == 0x1B) {
            serialInputLine = "";
            Serial.println(F("\r\n[CANCEL]"));
        } else if (c == '\b' || static_cast<uint8_t>(c) == 0x7F) {
            if (serialInputLine.length() > 0) {
                serialInputLine.remove(serialInputLine.length() - 1);
                Serial.print(F("\b \b"));
            }
        } else if (c >= 32 && c <= 126) {
            if (serialInputLine.length() < 95) {
                serialInputLine += c;
                Serial.write(c);
            } else {
                serialInputLine = "";
                Serial.println(F("\r\nERROR serial_command_overflow"));
            }
        }
    }
}

}  // namespace

void setup() {
    pinMode(BUTTON_PIN, INPUT_PULLUP);
    pinMode(LED_PIN, OUTPUT);
    digitalWrite(LED_PIN, LOW);

    Serial.begin(115200);
    delay(300);
    Serial.printf("\r\nBOOT %s version=%s tls=%d\r\n",
                  NODE_ID, FIRMWARE_VERSION, USE_MQTT_TLS);

    buildTopics();

    preferences.begin("ama", false);
    sampleIntervalMs = preferences.getUInt("interval", 2000);
    bootCount = preferences.getUInt("boots", 0) + 1;
    preferences.putUInt("boots", bootCount);

    littleFsReady = LittleFS.begin(true);
    if (littleFsReady) {
        Serial.println(F("LittleFS mounted successfully"));
    } else {
        Serial.println(F("LittleFS gagal diinisialisasi"));
    }
    bufferedMessages = countBufferedLines();

    WiFi.setAutoReconnect(false);
    mqttClient.setServer(MQTT_HOST, MQTT_PORT);
    mqttClient.setCallback(mqttCallback);
    mqttClient.setBufferSize(512);
    mqttClient.setKeepAlive(30);

    attemptWiFi();
}

void loop() {
    readSerialConsole();

    // LED otomatis: menyala saat tombol (pintu) ditekan atau suhu >= TEMP_ALARM_C.
    if (!ledManual) {
        const bool alarmNow = (digitalRead(BUTTON_PIN) == LOW) || (lastTempC >= TEMP_ALARM_C);
        digitalWrite(LED_PIN, alarmNow ? HIGH : LOW);
    }

    const bool wifiConnected = (WiFi.status() == WL_CONNECTED);
    if (wifiConnected) {
        if (!wifiWasConnected) {
            wifiWasConnected = true;
            wifiBackoffMs = BACKOFF_INITIAL_MS;
#if USE_MQTT_TLS
            configTime(7 * 3600, 0, "pool.ntp.org", "time.nist.gov");
#endif
            if (wifiLostAtMs != 0) {
                Serial.printf("STATE Wi-Fi connected IP=%s (recovery_ms=%lu)\r\n",
                              WiFi.localIP().toString().c_str(),
                              static_cast<unsigned long>(millis() - wifiLostAtMs));
                wifiLostAtMs = 0;
            } else {
                Serial.printf("STATE Wi-Fi connected IP=%s\r\n",
                              WiFi.localIP().toString().c_str());
            }
        }
#if ENABLE_WEB_OTA
        startOtaServerIfReady();
        otaServer.handleClient();
#endif
        if (faultNetActive && mqttClient.connected()) {
            mqttClient.disconnect();
        }
        attemptMqtt();
    } else {
        if (wifiWasConnected) {
            wifiWasConnected = false;
            wifiLostAtMs = millis();
            Serial.println(F("STATE Wi-Fi lost"));
        }
        if (mqttClient.connected()) {
            mqttClient.disconnect();
        }
        attemptWiFi();
    }

    if (mqttClient.connected() && !faultNetActive) {
        mqttClient.loop();
        flushBuffer();
    }

    const uint32_t now = millis();
    if (now - lastSampleMs >= sampleIntervalMs) {
        lastSampleMs = now;
        publishOrBuffer(makeTelemetryJson());
    }
    if (now - lastHealthMs >= HEALTH_INTERVAL_MS) {
        lastHealthMs = now;
        publishHealth();
    }

    delay(2);
}

