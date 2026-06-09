from datetime import datetime, timezone

from flask import Flask, jsonify, request


app = Flask(__name__)

PRESSURE_WEARING_THRESHOLD = 3000
HIGH_TEMPERATURE_THRESHOLD = 39.0
LOW_TEMPERATURE_THRESHOLD = 30.8
FIXED_LAT = 37.5665
FIXED_LNG = 126.9780

STATUS_LABELS = {
    "wearing": "\ucc29\uc6a9",
    "not_wearing": "\ubbf8\ucc29\uc6a9",
    "normal": "\uc815\uc0c1",
    "high_temperature": "\uace0\uc628 \uc704\ud5d8",
    "low_temperature": "\uc800\uc628 \uc704\ud5d8",
    "no_data": "\ub370\uc774\ud130 \uc5c6\uc74c",
}

latest_sensor_data = {
    "worker_id": None,
    "pressure": None,
    "temperature": None,
    "gps_lat": None,
    "gps_lng": None,
    "position_type": "fixed",
    "is_wearing": None,
    "gyro_x": None,
    "gyro_y": None,
    "gyro_z": None,
    "helmet_status": STATUS_LABELS["no_data"],
    "helmet_status_code": "no_data",
    "temperature_status": STATUS_LABELS["no_data"],
    "temperature_status_code": "no_data",
    "overall_status": STATUS_LABELS["no_data"],
    "overall_status_code": "no_data",
    "updated_at": None,
}


@app.after_request
def add_cors_headers(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    return response


def utc_now_iso():
    return datetime.now(timezone.utc).isoformat()


def parse_optional_bool(value):
    if value is None:
        return None
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return bool(value)
    if isinstance(value, str):
        normalized = value.strip().lower()
        if normalized in {"true", "1", "yes", "y"}:
            return True
        if normalized in {"false", "0", "no", "n"}:
            return False
    raise ValueError


def judge_status(pressure, temperature, is_wearing=None):
    if is_wearing is None:
        helmet_status = (
            "wearing" if pressure >= PRESSURE_WEARING_THRESHOLD else "not_wearing"
        )
    else:
        helmet_status = "wearing" if is_wearing else "not_wearing"

    if temperature >= HIGH_TEMPERATURE_THRESHOLD:
        temperature_status = "high_temperature"
    elif temperature < LOW_TEMPERATURE_THRESHOLD:
        temperature_status = "low_temperature"
    else:
        temperature_status = "normal"

    if helmet_status == "not_wearing":
        overall_status = "not_wearing"
    elif temperature_status != "normal":
        overall_status = temperature_status
    else:
        overall_status = "normal"

    return helmet_status, temperature_status, overall_status


@app.post("/api/sensor")
def receive_sensor_data():
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "JSON body is required"}), 400

    required_fields = [
        "worker_id",
        "pressure",
        "temperature",
    ]
    missing_fields = [field for field in required_fields if field not in data]
    if missing_fields:
        return jsonify({"error": "Missing required fields", "fields": missing_fields}), 400

    try:
        worker_id = str(data["worker_id"])
        pressure = int(data["pressure"])
        temperature = float(data["temperature"])
        gps_lat = float(data.get("gps_lat", FIXED_LAT))
        gps_lng = float(data.get("gps_lng", FIXED_LNG))
        is_wearing = parse_optional_bool(data.get("is_wearing"))
        gyro_x = float(data["gyro_x"]) if "gyro_x" in data else None
        gyro_y = float(data["gyro_y"]) if "gyro_y" in data else None
        gyro_z = float(data["gyro_z"]) if "gyro_z" in data else None
    except (TypeError, ValueError):
        return jsonify({"error": "Invalid sensor data type"}), 400

    helmet_status, temperature_status, overall_status = judge_status(
        pressure, temperature, is_wearing
    )

    latest_sensor_data.update(
        {
            "worker_id": worker_id,
            "pressure": pressure,
            "temperature": temperature,
            "gps_lat": gps_lat,
            "gps_lng": gps_lng,
            "position_type": "fixed",
            "is_wearing": helmet_status == "wearing",
            "gyro_x": gyro_x,
            "gyro_y": gyro_y,
            "gyro_z": gyro_z,
            "helmet_status": STATUS_LABELS[helmet_status],
            "helmet_status_code": helmet_status,
            "temperature_status": STATUS_LABELS[temperature_status],
            "temperature_status_code": temperature_status,
            "overall_status": STATUS_LABELS[overall_status],
            "overall_status_code": overall_status,
            "updated_at": utc_now_iso(),
        }
    )

    return jsonify({"message": "Sensor data received", "data": latest_sensor_data})


@app.get("/api/status")
def get_status():
    return jsonify(latest_sensor_data)


@app.get("/")
def index():
    return jsonify(
        {
            "message": "IoT smart helmet Flask server is running",
            "endpoints": {
                "POST /api/sensor": "Receive ESP32 sensor JSON data",
                "GET /api/status": "Return latest worker status",
            },
        }
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, debug=True)
