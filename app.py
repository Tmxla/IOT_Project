from datetime import datetime, timezone

from flask import Flask, jsonify, request


app = Flask(__name__)

PRESSURE_THRESHOLD = 500
TEMPERATURE_THRESHOLD = 35.0

STATUS_LABELS = {
    "wearing": "\ucc29\uc6a9",
    "not_wearing": "\ubbf8\ucc29\uc6a9",
    "normal": "\uc815\uc0c1",
    "high_temperature": "\uace0\uc628 \uc704\ud5d8",
    "emergency": "\uae34\uae09",
    "no_data": "\ub370\uc774\ud130 \uc5c6\uc74c",
}

latest_sensor_data = {
    "worker_id": None,
    "pressure": None,
    "temperature": None,
    "gps_lat": None,
    "gps_lng": None,
    "sos": False,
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


def to_bool(value):
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in {"true", "1", "yes", "on"}
    return bool(value)


def judge_status(pressure, temperature, sos):
    helmet_status = "wearing" if pressure >= PRESSURE_THRESHOLD else "not_wearing"
    temperature_status = (
        "high_temperature" if temperature >= TEMPERATURE_THRESHOLD else "normal"
    )

    if sos:
        overall_status = "emergency"
    elif helmet_status == "not_wearing":
        overall_status = "not_wearing"
    elif temperature_status == "high_temperature":
        overall_status = "high_temperature"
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
        "gps_lat",
        "gps_lng",
        "sos",
    ]
    missing_fields = [field for field in required_fields if field not in data]
    if missing_fields:
        return jsonify({"error": "Missing required fields", "fields": missing_fields}), 400

    try:
        worker_id = str(data["worker_id"])
        pressure = int(data["pressure"])
        temperature = float(data["temperature"])
        gps_lat = float(data["gps_lat"])
        gps_lng = float(data["gps_lng"])
        sos = to_bool(data["sos"])
    except (TypeError, ValueError):
        return jsonify({"error": "Invalid sensor data type"}), 400

    helmet_status, temperature_status, overall_status = judge_status(
        pressure, temperature, sos
    )

    latest_sensor_data.update(
        {
            "worker_id": worker_id,
            "pressure": pressure,
            "temperature": temperature,
            "gps_lat": gps_lat,
            "gps_lng": gps_lng,
            "sos": sos,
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
