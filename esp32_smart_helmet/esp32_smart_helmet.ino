#include <WiFi.h>
#include <HTTPClient.h>

const char* WIFI_SSID = "와이파이 이름";
const char* WIFI_PASSWORD = "와이파이 비밀번호";

// ESP32에서 localhost는 ESP32 자신을 의미합니다.
// Flask 서버가 실행 중인 노트북/PC의 Wi-Fi IP로 바꿔 주세요.
const char* SERVER_URL = "http://localhost:8000/api/sensor";

const char* WORKER_ID = "W01";

const int FSR_PIN = 4;        // ESP32-C3 ADC 가능 핀 예시: GPIO0~GPIO4
const int SOS_BUTTON_PIN = 3; // 버튼 한쪽은 GPIO3, 다른 한쪽은 GND

const float TEMP_TEST_VALUE = 32.5;
const float GPS_LAT = 37.5665;
const float GPS_LNG = 126.9780;
const unsigned long POST_INTERVAL_MS = 2000;

unsigned long lastPostTime = 0;

void connectWiFi() {
  Serial.print("Connecting to Wi-Fi");
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);

  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }

  Serial.println();
  Serial.print("Connected. ESP32 IP: ");
  Serial.println(WiFi.localIP());
}

String makeJsonPayload(int pressure, float temperature, bool sos) {
  String payload = "{";
  payload += "\"worker_id\":\"";
  payload += WORKER_ID;
  payload += "\",";
  payload += "\"pressure\":";
  payload += String(pressure);
  payload += ",";
  payload += "\"temperature\":";
  payload += String(temperature, 1);
  payload += ",";
  payload += "\"gps_lat\":";
  payload += String(GPS_LAT, 4);
  payload += ",";
  payload += "\"gps_lng\":";
  payload += String(GPS_LNG, 4);
  payload += ",";
  payload += "\"sos\":";
  payload += (sos ? "true" : "false");
  payload += "}";
  return payload;
}

void postSensorData(int pressure, float temperature, bool sos) {
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("Wi-Fi disconnected. Reconnecting...");
    connectWiFi();
  }

  HTTPClient http;
  String payload = makeJsonPayload(pressure, temperature, sos);

  http.begin(SERVER_URL);
  http.addHeader("Content-Type", "application/json");

  int statusCode = http.POST(payload);
  String response = http.getString();

  Serial.print("pressure=");
  Serial.print(pressure);
  Serial.print(", temperature=");
  Serial.print(temperature, 1);
  Serial.print(", sos=");
  Serial.println(sos ? "true" : "false");

  Serial.print("POST status: ");
  Serial.println(statusCode);
  Serial.print("Server response: ");
  Serial.println(response);
  Serial.println();

  http.end();
}

void setup() {
  Serial.begin(115200);
  delay(1000);

  pinMode(SOS_BUTTON_PIN, INPUT_PULLUP);
  analogReadResolution(12); // ESP32-C3 기본 ADC 범위: 0~4095

  connectWiFi();
}

void loop() {
  unsigned long now = millis();
  if (now - lastPostTime < POST_INTERVAL_MS) {
    return;
  }
  lastPostTime = now;

  int pressure = analogRead(FSR_PIN);
  float temperature = TEMP_TEST_VALUE; // DHT11/DHT22 연결 전 임시 온도값
  bool sos = digitalRead(SOS_BUTTON_PIN) == LOW;

  postSensorData(pressure, temperature, sos);
}
