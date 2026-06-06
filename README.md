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
- 압력 임계값: `500`
- 온도 임계값: `35.0`
- `sos`가 `true`이면 전체 상태는 `긴급`
- 압력이 `500`보다 낮으면 안전모 상태는 `미착용`
- 온도가 `35.0` 이상이면 온도 상태는 `고온 위험`
- GPS는 실내 테스트를 위해 고정 좌표 사용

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
  "pressure": 720,
  "temperature": 32.5,
  "gps_lat": 37.5665,
  "gps_lng": 126.9780,
  "sos": false
}
```

### 현재 상태 조회

`GET http://localhost:8000/api/status`

응답 예시:

```json
{
  "worker_id": "W01",
  "pressure": 720,
  "temperature": 32.5,
  "gps_lat": 37.5665,
  "gps_lng": 126.978,
  "sos": false,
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
python sensor_simulator.py --pressure 720 --temperature 32.5
python sensor_simulator.py --pressure 300 --temperature 32.5
python sensor_simulator.py --pressure 720 --temperature 36.5
python sensor_simulator.py --pressure 720 --temperature 32.5 --sos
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

## ESP32 핀 예시

보드마다 핀 표기가 다를 수 있으니 실제 ESP32-C3 SuperMini 핀맵을 한 번 확인하세요.

| 부품 | ESP32-C3 예시 핀 | 설명 |
| --- | --- | --- |
| FSR402 압력 센서 | GPIO4 | ADC 입력 |
| SOS 버튼 | GPIO3 | `INPUT_PULLUP`, 누르면 GND 연결 |
| DHT11/DHT22 데이터 | GPIO10 | 추후 온도 센서 연결 시 사용 |
| GND | GND | 공통 접지 |
| 3.3V | 3V3 | 센서 전원 |

FSR402는 10kΩ 저항과 함께 전압 분배 회로로 연결합니다.

```text
3.3V ─ FSR402 ─ GPIO4(ADC) ─ 10kΩ ─ GND
```

SOS 버튼은 한쪽을 GPIO3, 다른 한쪽을 GND에 연결합니다. 코드에서 `INPUT_PULLUP`을 사용하므로 버튼을 누르면 `sos = true`가 됩니다.
