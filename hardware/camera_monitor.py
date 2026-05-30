#!/usr/bin/env python3
"""
CyberGuard AI — Camera Motion Monitor (Option F)

Detects motion via webcam using OpenCV. Posts events to backend.

Usage:
  python hardware/camera_monitor.py
  python hardware/camera_monitor.py --backend http://localhost:8000 --camera 0
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import time

try:
    import httpx
except ImportError:
    print("Install: pip install httpx")
    sys.exit(1)

try:
    import cv2
    import numpy as np
    HAS_CV2 = True
except ImportError:
    HAS_CV2 = False


async def post_event(backend: str, payload: dict) -> None:
    url = f"{backend.rstrip('/')}/api/hardware/events"
    async with httpx.AsyncClient(timeout=10.0) as client:
        await client.post(url, json=payload)


def run_opencv_monitor(backend: str, camera_id: int, threshold: int = 5000) -> None:
    cap = cv2.VideoCapture(camera_id)
    if not cap.isOpened():
        print(f"Cannot open camera {camera_id}")
        sys.exit(1)

    print(f"Camera monitor started (device {camera_id}) → {backend}")
    ret, prev = cap.read()
    if not ret:
        sys.exit(1)
    prev_gray = cv2.cvtColor(prev, cv2.COLOR_BGR2GRAY)
    prev_gray = cv2.GaussianBlur(prev_gray, (21, 21), 0)
    last_alert = 0

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

    while True:
        ret, frame = cap.read()
        if not ret:
            break
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        gray = cv2.GaussianBlur(gray, (21, 21), 0)
        diff = cv2.absdiff(prev_gray, gray)
        _, thresh = cv2.threshold(diff, 25, 255, cv2.THRESH_BINARY)
        motion_pixels = int(cv2.countNonZero(thresh))
        prev_gray = gray

        now = time.time()
        if motion_pixels > threshold and (now - last_alert) > 10:
            last_alert = now
            risk = "high" if motion_pixels > threshold * 3 else "medium"
            payload = {
                "device_type": "camera",
                "action": "motion_detected",
                "device_name": f"Webcam-{camera_id}",
                "risk_level": risk,
                "metadata_json": json.dumps({"motion_pixels": motion_pixels, "threshold": threshold}),
            }
            loop.run_until_complete(post_event(backend, payload))
            print(f"[ALERT] Motion detected: {motion_pixels} pixels (risk={risk})")

        time.sleep(0.3)

    cap.release()


async def run_simulated_monitor(backend: str) -> None:
    """Fallback when OpenCV/camera not available — periodic simulated events for demo."""
    print(f"Camera monitor (SIMULATED — no OpenCV/camera) → {backend}")
    print("Install opencv-python-headless for real camera detection.")
    events = [
        ("motion_detected", "low", {"zone": "front"}),
        ("motion_detected", "medium", {"zone": "office", "motion_pixels": 12000}),
        ("unauthorized_access", "high", {"zone": "back", "motion_pixels": 45000}),
    ]
    i = 0
    while True:
        action, risk, meta = events[i % len(events)]
        payload = {
            "device_type": "camera",
            "action": action,
            "device_name": "Webcam-0",
            "risk_level": risk,
            "metadata_json": json.dumps({**meta, "simulated": True}),
        }
        await post_event(backend, payload)
        print(f"[SIM] Camera event: {action} ({risk})")
        i += 1
        await asyncio.sleep(30)


def main() -> None:
    parser = argparse.ArgumentParser(description="CyberGuard Camera Monitor")
    parser.add_argument("--backend", default=os.environ.get("CYBERGUARD_BACKEND", "http://localhost:8000"))
    parser.add_argument("--camera", type=int, default=0)
    parser.add_argument("--simulate", action="store_true", help="Force simulated mode")
    args = parser.parse_args()

    if HAS_CV2 and not args.simulate:
        run_opencv_monitor(args.backend, args.camera)
    else:
        asyncio.run(run_simulated_monitor(args.backend))


if __name__ == "__main__":
    main()
