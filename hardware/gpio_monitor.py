#!/usr/bin/env python3
"""
CyberGuard AI — GPIO / Door Sensor Monitor (Option F)

Monitors Raspberry Pi GPIO pins or simulates door/motion sensor events.

Usage (Raspberry Pi):
  python hardware/gpio_monitor.py --pin 17

Usage (Demo/simulation):
  python hardware/gpio_monitor.py --simulate
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import random
import sys
import time

try:
    import httpx
except ImportError:
    print("Install: pip install httpx")
    sys.exit(1)

try:
    import RPi.GPIO as GPIO
    HAS_GPIO = True
except ImportError:
    HAS_GPIO = False


async def post_event(backend: str, payload: dict) -> None:
    url = f"{backend.rstrip('/')}/api/hardware/events"
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.post(url, json=payload)
        print(f"[OK] GPIO event → {payload['action']} ({resp.status_code})")


def run_gpio_monitor(backend: str, pin: int) -> None:
    GPIO.setmode(GPIO.BCM)
    GPIO.setup(pin, GPIO.IN, pull_up_down=GPIO.PUD_UP)
    print(f"GPIO monitor on pin {pin} → {backend}")

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    last_state = GPIO.input(pin)
    last_alert = 0

    while True:
        state = GPIO.input(pin)
        now = time.time()
        if state != last_state and (now - last_alert) > 5:
            last_alert = now
            action = "door_opened" if state == GPIO.LOW else "door_closed"
            risk = "high" if action == "door_opened" else "low"
            payload = {
                "device_type": "gpio",
                "action": action,
                "device_name": f"GPIO-Pin-{pin}",
                "risk_level": risk,
                "metadata_json": json.dumps({"pin": pin, "state": int(state)}),
            }
            loop.run_until_complete(post_event(backend, payload))
        last_state = state
        time.sleep(0.2)


async def run_simulated(backend: str) -> None:
    print(f"GPIO monitor (SIMULATED) → {backend}")
    sensors = [
        ("GPIO-Pin-17", "door_opened", "medium"),
        ("GPIO-Pin-27", "window_breach", "critical"),
        ("PIR-Sensor-1", "motion_sensor", "low"),
        ("GPIO-Pin-22", "door_forced", "critical"),
    ]
    while True:
        name, action, risk = random.choice(sensors)
        payload = {
            "device_type": "gpio",
            "action": action,
            "device_name": name,
            "risk_level": risk,
            "metadata_json": json.dumps({"simulated": True}),
        }
        await post_event(backend, payload)
        await asyncio.sleep(random.randint(20, 60))


def main() -> None:
    parser = argparse.ArgumentParser(description="CyberGuard GPIO Monitor")
    parser.add_argument("--backend", default=os.environ.get("CYBERGUARD_BACKEND", "http://localhost:8000"))
    parser.add_argument("--pin", type=int, default=17)
    parser.add_argument("--simulate", action="store_true")
    args = parser.parse_args()

    if HAS_GPIO and not args.simulate:
        run_gpio_monitor(args.backend, args.pin)
    else:
        asyncio.run(run_simulated(args.backend))


if __name__ == "__main__":
    main()
