#!/usr/bin/env python3
"""
CyberGuard AI — Smart USB Attack Detector (Hardware Module)

Monitors USB insert/remove events on Linux via pyudev.
Sends events to CyberGuard backend with AI-assisted risk scoring.

Usage:
  python hardware/usb_monitor.py
  python hardware/usb_monitor.py --backend http://localhost:8000
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
from datetime import datetime, timezone

try:
    import httpx
    import pyudev
except ImportError:
    print("Install: pip install pyudev httpx")
    sys.exit(1)

# Known trusted vendors (customize for your lab/demo)
TRUSTED_VENDORS = {
    "046d",  # Logitech
    "8087",  # Intel
    "0951",  # Kingston (example trusted)
    "0781",  # SanDisk
}

SUSPICIOUS_KEYWORDS = {"rubber", "ducky", "badusb", "hack", "attack", "unknown"}


def assess_usb_risk(vendor: str, product: str, serial: str) -> tuple[int, str, str]:
    vendor_id = vendor.lower().replace("0x", "")[:4]
    score = 0
    reasons: list[str] = []

    if vendor_id and vendor_id not in TRUSTED_VENDORS:
        score += 40
        reasons.append(f"Unknown vendor ID: {vendor_id}")

    combined = f"{vendor} {product} {serial}".lower()
    for kw in SUSPICIOUS_KEYWORDS:
        if kw in combined:
            score += 30
            reasons.append(f"Suspicious keyword: {kw}")

    if serial in {"", "unknown", "000000000000"}:
        score += 15
        reasons.append("Missing or generic serial number")

    if score >= 60:
        level = "critical"
    elif score >= 35:
        level = "high"
    elif score >= 15:
        level = "medium"
    else:
        level = "low"

    analysis = "; ".join(reasons) if reasons else "Device appears normal — verify before use."
    return min(100, score), level, analysis


async def post_event(backend: str, payload: dict) -> None:
    url = f"{backend.rstrip('/')}/api/usb/events"
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(url, json=payload)
            if resp.status_code == 200:
                print(f"[OK] {payload['action']} → {payload['product']} (risk: {payload['risk_level']})")
            else:
                print(f"[ERR] Backend returned {resp.status_code}")
    except httpx.HTTPError as exc:
        print(f"[ERR] Could not reach backend: {exc}")


def device_info(device: pyudev.Device) -> dict:
    return {
        "vendor": device.get("ID_VENDOR_ID", device.get("ID_VENDOR", "unknown")),
        "product": device.get("ID_MODEL", device.get("ID_MODEL_ID", "unknown")),
        "serial": device.get("ID_SERIAL_SHORT", "unknown"),
        "path": device.device_node or device.sys_path,
    }


async def handle_action(action: str, device: pyudev.Device, backend: str) -> None:
    info = device_info(device)
    score, level, analysis = assess_usb_risk(info["vendor"], info["product"], info["serial"])

    if action == "add" and level in {"high", "critical"}:
        analysis = f"⚠ ALERT: Unknown USB detected at {datetime.now(timezone.utc).isoformat()}. {analysis}"

    payload = {
        "action": action,
        "vendor": str(info["vendor"]),
        "product": str(info["product"]),
        "serial": str(info["serial"]),
        "device_path": str(info["path"]),
        "risk_score": score,
        "risk_level": level,
        "ai_analysis": analysis,
    }
    await post_event(backend, payload)


def main() -> None:
    parser = argparse.ArgumentParser(description="CyberGuard USB Attack Detector")
    parser.add_argument("--backend", default=os.environ.get("CYBERGUARD_BACKEND", "http://localhost:8000"))
    args = parser.parse_args()

    context = pyudev.Context()
    monitor = pyudev.Monitor.from_netlink(context)
    monitor.filter_by(subsystem="usb")

    print(f"CyberGuard USB Monitor started → {args.backend}")
    print("Waiting for USB events... (Ctrl+C to stop)")

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

    for device in iter(monitor.poll, None):
        action = device.action
        if action in {"add", "remove"}:
            loop.run_until_complete(handle_action(action, device, args.backend))


if __name__ == "__main__":
    main()
