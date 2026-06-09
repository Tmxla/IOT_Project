# 저비용 IoT 스마트 안전모 서버

ESP32-C3 SuperMini가 전송하는 안전모 센서 데이터를 Flask 서버에서 받아 현재 작업자 상태를 JSON으로 제공하는 기말 대체 프로젝트용 예제입니다.

## 프로젝트 구조

```text
IOT_Project/
├── app.py
├── sensor_simulator.py
├── requirements.txt
├── README.md
└── esp32_smart_helmet/
    └── esp32_smart_helmet.ino
```

## 기능

- `POST /api/sensor`: ESP32에서 보낸 JSON 센서 데이터 수신
- `GET /api/status`: 최신 작업자 상태 반환
- 착용 감지 압력 임계값: `3000`
- 온도 임계값: `39.0` 이상 또는 `33.0` 미만
- 압력이 `3000` 이상이면 안전모 상태를 `착용`으로 진입
- 착용 이후 미착용 전환은 MPU6050 자이로/가속도 움직임으로 판단
- 온도가 `39.0` 이상이면 온도 상태는 `고온 위험`
- 온도가 `33.0` 미만이면 온도 상태는 `저온 위험`
- GPS 모듈은 제외하고 대시보드 표시용 고정 좌표 사용

## 실행 방법

### 1. 가상환경 생성 및 패키지 설치

macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

PowerShell에서 실행 정책 오류가 나면 같은 터미널에서 아래 명령을 먼저 실행합니다.

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

### 2. Flask 서버 실행

```bash
python app.py
```

서버 주소:

```text
http://localhost:8000
```

ESP32에서는 `localhost`를 사용할 수 없으므로, 노트북/PC의 Wi-Fi IP 주소를 넣어야 합니다.

예시:

```text
http://192.168.0.10:8000/api/sensor
```

macOS에서 현재 Wi-Fi IP 확인:

```bash
ipconfig getifaddr en0
```

Windows에서 현재 IP 확인:

```powershell
ipconfig
```

## API 사용법

### 센서 데이터 전송

`POST http://localhost:8000/api/sensor`

```json
{
  "worker_id": "W01",
  "pressure": 3500,
  "temperature": 36.5,
  "gps_lat": 37.5665,
  "gps_lng": 126.9780,
  "is_wearing": true,
  "gyro_x": 0.12,
  "gyro_y": -0.05,
  "gyro_z": 0.03
}
```

### 현재 상태 조회

`GET http://localhost:8000/api/status`

응답 예시:

```json
{
  "worker_id": "W01",
  "pressure": 3500,
  "temperature": 36.5,
  "gps_lat": 37.5665,
  "gps_lng": 126.978,
  "position_type": "fixed",
  "is_wearing": true,
  "gyro_x": 0.12,
  "gyro_y": -0.05,
  "gyro_z": 0.03,
  "helmet_status": "착용",
  "helmet_status_code": "wearing",
  "temperature_status": "정상",
  "temperature_status_code": "normal",
  "overall_status": "정상",
  "overall_status_code": "normal",
  "updated_at": "2026-06-06T12:34:56.000000+00:00"
}
```

대시보드는 이 주소를 주기적으로 호출하면 됩니다.

```javascript
const response = await fetch("http://localhost:8000/api/status");
const status = await response.json();
```

## 센서 시뮬레이터 테스트

터미널 1에서 Flask 서버 실행:

```bash
source .venv/bin/activate
python app.py
```

터미널 2에서 가짜 센서 데이터 전송:

```bash
source .venv/bin/activate
python sensor_simulator.py
```

상황별 테스트:

```bash
python sensor_simulator.py --pressure 3500 --temperature 36.5
python sensor_simulator.py --pressure 3500 --temperature 36.5 --is-wearing false
python sensor_simulator.py --pressure 3500 --temperature 40.0
python sensor_simulator.py --pressure 3500 --temperature 32.0
```

2초마다 랜덤 데이터 전송:

```bash
python sensor_simulator.py --loop
```

서버 주소를 직접 지정할 수도 있습니다.

```bash
python sensor_simulator.py --url http://192.168.0.10:8000/api/sensor
```

## ESP32 Arduino 코드 사용법

1. Arduino IDE에서 `esp32_smart_helmet/esp32_smart_helmet.ino`를 엽니다.
2. 보드 매니저에서 ESP32 보드 패키지를 설치합니다.
3. 보드는 `ESP32C3 Dev Module` 계열로 선택합니다.
4. 코드 상단의 `WIFI_SSID`, `WIFI_PASSWORD`, `SERVER_URL`을 수정합니다.
5. 업로드 후 시리얼 모니터를 `115200` baud로 엽니다.
6. 압력값과 서버 응답이 2초마다 출력되는지 확인합니다.

MPU6050의 온도값은 주변 온도나 체온이 아니라 센서 칩 내부 온도에 가깝습니다. 데모에서는 온도 위험 판단용 테스트값으로 사용합니다.
압력 센서는 `3000` 이상일 때 착용 시작 신호로만 사용하고, 착용 이후 탈착 여부는 MPU6050 움직임 변화로 판단합니다.

## ESP32 핀 예시

보드마다 핀 표기가 다를 수 있으니 실제 ESP32-C3 SuperMini 핀맵을 한 번 확인하세요.

| 부품 | ESP32-C3 예시 핀 | 설명 |
| --- | --- | --- |
| FSR402 압력 센서 | GPIO2 | ADC 입력 |
| MPU6050 SDA | GPIO8 | I2C 데이터 |
| MPU6050 SCL | GPIO9 | I2C 클럭 |
| GND | GND | 공통 접지 |
| 3.3V | 3V3 | 센서 전원 |

FSR402는 10kΩ 저항과 함께 전압 분배 회로로 연결합니다.

```text
3.3V ─ FSR402 ─ GPIO2(ADC) ─ 10kΩ ─ GND
```

MPU6050은 I2C로 연결합니다.

```text
MPU6050 VCC ─ 3V3
MPU6050 GND ─ GND
MPU6050 SDA ─ GPIO8
MPU6050 SCL ─ GPIO9
```
