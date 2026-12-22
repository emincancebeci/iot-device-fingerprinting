"""Smoke-test the packaged local demo with a synthetic Ethernet capture."""

from argparse import ArgumentParser
from pathlib import Path
from secrets import token_hex
from tempfile import TemporaryDirectory
from time import monotonic, sleep

from fastapi.testclient import TestClient
from scapy.layers.l2 import Ether
from scapy.utils import wrpcap

from backend.app.main import ROOT, create_app


MACS = ("02:00:00:00:00:01", "02:00:00:00:00:02")


def write_capture(path):
    packets = []
    for minute in range(3):
        for mac in MACS:
            for offset in range(5):
                packet = Ether(src=mac, dst="ff:ff:ff:ff:ff:ff") / b"local-demo"
                packet.time = 1600000020 + minute * 60 + offset
                packets.append(packet)
    with path.open("xb") as stream:
        wrpcap(stream, packets)


def await_result(client, path, headers):
    deadline = monotonic() + 30
    while monotonic() < deadline:
        status = client.get(path, headers=headers).raise_for_status().json()
        if status["status"] == "completed":
            return client.get(path + "/result", headers=headers).raise_for_status()
        if status["status"] == "failed":
            raise RuntimeError(f"Demo analysis failed: {status['error']}")
        sleep(0.1)
    raise RuntimeError("Demo analysis did not finish within 30 seconds")


def read_observations(client, path, headers):
    return tuple(client.get(path + suffix, headers=headers).raise_for_status().json()
                 for suffix in ("/devices", "/alerts"))


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--write-capture", type=Path, metavar="PCAP", help="Only generate the demo capture")
    args = parser.parse_args()
    if args.write_capture is not None:
        try:
            write_capture(args.write_capture)
        except FileExistsError:
            parser.error("Output already exists; choose a new file name")
        print(args.write_capture)
        return

    dist = ROOT / "frontend/dist"
    if not (dist / "index.html").is_file():
        raise SystemExit("Build the frontend first: npm --prefix frontend run build")
    token = token_hex(24)
    headers = {"Authorization": f"Bearer {token}"}
    with TemporaryDirectory(prefix="iot-demo-check-") as directory:
        work = Path(directory)
        capture = work / "demo.pcap"
        write_capture(capture)
        options = {"token": token, "db_path": work / "analyses.sqlite3", "frontend_dir": dist}
        with TestClient(create_app(**options)) as client:
            home = client.get("/").raise_for_status()
            if "IoT Trafik Analizi" not in home.text:
                raise RuntimeError("Unexpected packaged panel")
            response = client.post("/api/analyses", content=capture.read_bytes(), headers={
                **headers, "X-Capture-Name": capture.name, "Content-Type": "application/octet-stream",
            }).raise_for_status()
            if response.status_code != 202:
                raise RuntimeError("Upload did not return an analysis ID")
            path = "/api" + response.headers["Location"]
            result = await_result(client, path, headers)
            payload = result.json()
            windows = payload["windows"]
            scored = [row for row in windows if row["confidence"] is not None]
            if len(windows) != 6 or len(scored) != 2 or {row["mac"] for row in scored} != set(MACS):
                raise RuntimeError("Expected six device windows and exactly one scored window per MAC")
            devices, alerts = read_observations(client, path, headers)
            if [d["mac"] for d in devices] != list(MACS) or any(
                d["unscored"] != 2 or d["known"] + d["unknown"] != 1 for d in devices
            ):
                raise RuntimeError("Device inventory differs from the synthetic capture")
            expected = sorted((row["mac"], row["window_start_utc"], row["confidence"]) for row in scored
                              if row["confidence"] < payload["threshold"])
            if sorted((a["mac"], a["window_start_utc"], a["confidence"]) for a in alerts) != expected:
                raise RuntimeError("Expected one alert per low-confidence window")
        with TestClient(create_app(**options)) as client:
            persisted = client.get(path + "/result", headers=headers).raise_for_status()
            if persisted.content != result.content:
                raise RuntimeError("Result changed after reopening the database")
            if read_observations(client, path, headers) != (devices, alerts):
                raise RuntimeError("Device inventory or alerts changed after reopening the database")
            recent = client.get("/api/analyses", headers=headers).raise_for_status().json()
            if len(recent) != 1 or recent[0]["capture_name"] != capture.name or (
                recent[0]["device_count"], recent[0]["alert_count"]
            ) != (len(devices), len(alerts)):
                raise RuntimeError("Recent analyses list did not persist capture metadata and counts")
    print(f"Demo check passed: 2 synthetic devices, 6 windows, 2 scored, {len(alerts)} alerts; all persisted.")


if __name__ == "__main__":
    main()
