import argparse
import json
import random
import time
from urllib import error, request


DEFAULT_SERVER_URL = "http://localhost:5000/api/sensor"


def make_payload(worker_id, pressure, temperature, sos):
    return {
        "worker_id": worker_id,
        "pressure": pressure,
        "temperature": temperature,
        "gps_lat": 37.5665,
        "gps_lng": 126.9780,
        "sos": sos,
    }


def send_payload(server_url, payload):
    body = json.dumps(payload).encode("utf-8")
    http_request = request.Request(
        server_url,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    with request.urlopen(http_request, timeout=5) as response:
        response_body = response.read().decode("utf-8")
        return response.status, json.loads(response_body)


def build_parser():
    parser = argparse.ArgumentParser(description="Send fake smart helmet sensor data.")
    parser.add_argument("--url", default=DEFAULT_SERVER_URL, help="Flask sensor API URL")
    parser.add_argument("--worker-id", default="W01", help="Worker ID")
    parser.add_argument("--pressure", type=int, help="FSR pressure value")
    parser.add_argument("--temperature", type=float, help="Temperature value")
    parser.add_argument("--sos", action="store_true", help="Send SOS emergency state")
    parser.add_argument(
        "--loop",
        action="store_true",
        help="Send random sensor data every 2 seconds",
    )
    return parser


def main():
    args = build_parser().parse_args()

    while True:
        pressure = args.pressure
        temperature = args.temperature

        if pressure is None:
            pressure = random.randint(300, 800)
        if temperature is None:
            temperature = round(random.uniform(28.0, 38.0), 1)

        payload = make_payload(args.worker_id, pressure, temperature, args.sos)

        try:
            status, response_json = send_payload(args.url, payload)
        except error.URLError as exc:
            print(f"Request failed: {exc}")
        else:
            print(f"POST {args.url} -> HTTP {status}")
            print(json.dumps(payload, ensure_ascii=False, indent=2))
            print(json.dumps(response_json, ensure_ascii=False, indent=2))

        if not args.loop:
            break

        print("Waiting 2 seconds...\n")
        time.sleep(2)


if __name__ == "__main__":
    main()
