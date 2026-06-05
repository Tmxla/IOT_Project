# IoT Smart Helmet Flask Server

Flask server for receiving smart helmet sensor data from an ESP32-C3.

## Run

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

If PowerShell blocks activation, run this once in the same terminal:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

After the server starts, use these endpoints:

- `POST http://localhost:5000/api/sensor`
- `GET http://localhost:5000/api/status`

When the ESP32 sends data, use the Flask PC's Wi-Fi IP address instead of
`localhost`.

Example:

```text
http://192.168.0.10:5000/api/sensor
```

## POST JSON Example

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

## Sensor Simulator

Open two terminals.

Terminal 1: start Flask.

```powershell
.\.venv\Scripts\Activate.ps1
python app.py
```

Terminal 2: send fake sensor data.

```powershell
.\.venv\Scripts\Activate.ps1
python sensor_simulator.py
```

Send specific test cases:

```powershell
python sensor_simulator.py --pressure 720 --temperature 32.5
python sensor_simulator.py --pressure 300 --temperature 32.5
python sensor_simulator.py --pressure 720 --temperature 36.5
python sensor_simulator.py --pressure 720 --temperature 32.5 --sos
```

Send random data every 2 seconds:

```powershell
python sensor_simulator.py --loop
```

## Status Rules

- Pressure threshold: `500`
- Temperature threshold: `35.0`
- If `sos` is `true`, `overall_status` becomes `emergency`
- If pressure is lower than `500`, `helmet_status` becomes `not_wearing`
- If temperature is `35.0` or higher, `temperature_status` becomes `high_temperature`
