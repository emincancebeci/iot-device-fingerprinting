"""Build per-analysis inventory and low-confidence events from saved decisions."""

import json


def observations(result):
    report = json.loads(result)
    devices, alerts = {}, []
    for row in report["windows"]:
        mac, start = row["mac"], row["window_start_utc"]
        if mac not in devices:
            devices[mac] = {
                "mac": mac, "first_utc": start, "last_utc": start, "known": 0, "unknown": 0,
                "unscored": 0, "latest_utc": None, "latest_status": None, "confidence": None,
                "last_known_label": None, "last_known_utc": None,
            }
        device = devices[mac]
        device["first_utc"] = min(device["first_utc"], start)
        device["last_utc"] = max(device["last_utc"], start)
        status = row["status"]
        if status in ("boundary_window", "insufficient_data"):
            device["unscored"] += 1
            continue
        score, threshold = row["confidence"], report["threshold"]
        if status not in ("known", "unknown_candidate") or not 0 <= score <= 1 or not 0 <= threshold <= 1:
            raise ValueError("Invalid scored window")
        if (score < threshold) != (status == "unknown_candidate"):
            raise ValueError("Window decision disagrees with the saved threshold")
        if device["latest_utc"] is None or start > device["latest_utc"]:
            device.update(latest_utc=start, latest_status=status, confidence=score)
        if status == "known":
            device["known"] += 1
            if device["last_known_utc"] is None or start > device["last_known_utc"]:
                device.update(last_known_label=row["label"], last_known_utc=start)
        else:
            device["unknown"] += 1
            alerts.append((mac, start, score, threshold, report["candidate"], "low_confidence"))
    return devices.values(), alerts
