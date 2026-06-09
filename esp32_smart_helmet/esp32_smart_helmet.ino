#include <WiFi.h>
#include <HTTPClient.h>
#include <Adafruit_MPU6050.h>
#include <Adafruit_Sensor.h>
#include <Wire.h>
#include <math.h>

Adafruit_MPU6050 mpu;

// --- 와이파이 및 백엔드 설정 ---
const char* WIFI_SSID = "CR";
const char* WIFI_PASSWORD = "qwertyuiop";
const char* SERVER_URL = "http://10.29.54.50:8000/api/sensor";

const char* WORKER_ID = "W01";
const int FSR_PIN = 2;        

// --- 임계값 설정 ---
const int PRESS_THRESHOLD = 3000;
const float GYRO_LIFT_THRESHOLD = 1.2;
const float ACCEL_LIFT_DELTA_THRESHOLD = 2.5;
const unsigned long WEAR_SETTLE_MS = 1200;

// --- 상태 및 센서 제어 변수 ---
bool isWearing = false; 
float last_gyro_x = 0;
float last_gyro_y = 0;
float last_gyro_z = 0;
float last_accel_x = 0;
float last_accel_y = 0;
float last_accel_z = 0;

float currentActualTemperature = 25.0; // 실제 센서 온도를 담을 전역 변수

// GPS 모듈은 제외하고, 대시보드 호환용 고정 좌표만 전송합니다.
const float FIXED_LAT = 37.5665;
const float FIXED_LNG = 126.9780;
const unsigned long POST_INTERVAL_MS = 2000;

unsigned long lastPostTime = 0;
unsigned long wearingSince = 0;

// --- 와이파이 연결 함수 ---
void connectWiFi() {
  Serial.print("Connecting to Wi-Fi");
  WiFi.mode(WIFI_STA);
  WiFi.setTxPower(WIFI_POWER_11dBm); // 전압 강하 디스커넥트 방지

  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);

  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }

  Serial.println();
  Serial.print("Connected. ESP32 IP: ");
  Serial.println(WiFi.localIP());
}

// --- Flask 서버 규격 JSON 생성기 ---
String makeJsonPayload(int pressure, float temperature, bool wearing, float gyroX, float gyroY, float gyroZ) {
  String payload = "{";
  payload += "\"worker_id\":\"";   payload += WORKER_ID;              payload += "\",";
  payload += "\"pressure\":";      payload += String(pressure);        payload += ",";
  payload += "\"temperature\":";   payload += String(temperature, 1);  payload += ",";
  payload += "\"gps_lat\":";       payload += String(FIXED_LAT, 4);    payload += ",";
  payload += "\"gps_lng\":";       payload += String(FIXED_LNG, 4);    payload += ",";
  payload += "\"is_wearing\":";    payload += wearing ? "true" : "false"; payload += ",";
  payload += "\"gyro_x\":";        payload += String(gyroX, 2);       payload += ",";
  payload += "\"gyro_y\":";        payload += String(gyroY, 2);       payload += ",";
  payload += "\"gyro_z\":";        payload += String(gyroZ, 2);
  payload += "}";
  return payload;
}

// --- HTTP POST 데이터 전송 함수 ---
void postSensorData(int pressure, float temperature, bool wearing, float gyroX, float gyroY, float gyroZ) {
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("Wi-Fi disconnected. Reconnecting...");
    connectWiFi();
  }

  HTTPClient http;
  String payload = makeJsonPayload(pressure, temperature, wearing, gyroX, gyroY, gyroZ);

  http.begin(SERVER_URL);
  http.addHeader("Content-Type", "application/json");
  http.addHeader("Connection", "close"); 

  int statusCode = http.POST(payload);
  String response = http.getString();

  Serial.print(wearing ? "[착용중] " : "[미착용] ");
  Serial.print("pressure=");         Serial.print(pressure);
  Serial.print(", temperature=");    Serial.print(temperature, 1);
  Serial.print(", gyro_x=");         Serial.print(gyroX, 2);
  Serial.print(", gyro_y=");         Serial.print(gyroY, 2);
  Serial.print(", gyro_z=");         Serial.print(gyroZ, 2);
  Serial.println();

  Serial.print("POST status: ");     Serial.println(statusCode); 
  Serial.print("Server response: "); Serial.println(response);
  Serial.println();

  http.end();
}

// --- 초기 설정 ---
void setup() {
  Serial.begin(115200);
  delay(1000);

  analogReadResolution(12); 
  analogSetAttenuation(ADC_11db); 

  Wire.begin(8, 9); 
  if (!mpu.begin()) {
    Serial.println("MPU6050 센서 오류!");
    while (1) delay(10);
  }

  connectWiFi();
}

// --- 메인 루프 ---
void loop() {
  // 자이로 및 온도 센서 실시간 값 받아오기
  sensors_event_t a, g, temp;
  mpu.getEvent(&a, &g, &temp);

  // MPU6050 센서가 측정한 실제 온도를 변수에 실시간 갱신
  currentActualTemperature = temp.temperature; 

  // 변동량 계산: 압력은 착용 시작, 탈착은 위로 들어올리는 움직임으로 판단
  float delta_gyro_x = fabs(g.gyro.x - last_gyro_x);
  float delta_gyro_y = fabs(g.gyro.y - last_gyro_y);
  float delta_gyro_z = fabs(g.gyro.z - last_gyro_z);
  float delta_accel_x = fabs(a.acceleration.x - last_accel_x);
  float delta_accel_y = fabs(a.acceleration.y - last_accel_y);
  float delta_accel_z = fabs(a.acceleration.z - last_accel_z);
  float accel_delta = sqrt(
    delta_accel_x * delta_accel_x +
    delta_accel_y * delta_accel_y +
    delta_accel_z * delta_accel_z
  );
  bool liftMotionDetected =
    delta_gyro_x > GYRO_LIFT_THRESHOLD ||
    delta_gyro_y > GYRO_LIFT_THRESHOLD ||
    delta_gyro_z > GYRO_LIFT_THRESHOLD ||
    accel_delta > ACCEL_LIFT_DELTA_THRESHOLD;
  
  int pressure = analogRead(FSR_PIN);
  unsigned long now = millis();

  // 착용 및 탈착 핵심 알고리즘 작동
  if (!isWearing) {
    if (pressure >= PRESS_THRESHOLD) {
      isWearing = true;
      wearingSince = now;
      Serial.println("\n>>> [알림] 안전모 착용 감지! <<<");
    }
  } else {
    if (now - wearingSince > WEAR_SETTLE_MS && liftMotionDetected) {
      isWearing = false;
      Serial.println("\n>>> [알림] 위로 들어올리는 움직임으로 안전모 탈착 감지! <<<");
    }
  }

  // 데이터 백엔드 전송 주기 제어 (2초마다)
  if (now - lastPostTime >= POST_INTERVAL_MS) {
    lastPostTime = now;
    
    // 실제 센서 온도(currentActualTemperature)를 백엔드로 전송
    postSensorData(pressure, currentActualTemperature, isWearing, g.gyro.x, g.gyro.y, g.gyro.z); 
  }

  // 다음 루프를 위한 자이로 값 저장
  last_gyro_x = g.gyro.x;
  last_gyro_y = g.gyro.y;
  last_gyro_z = g.gyro.z;
  last_accel_x = a.acceleration.x;
  last_accel_y = a.acceleration.y;
  last_accel_z = a.acceleration.z;
  
  delay(200); 
}
