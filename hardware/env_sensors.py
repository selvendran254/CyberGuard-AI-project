#!/usr/bin/env python3
"""H4 — Environmental Sensors (temp, humidity, smoke). Usage: python hardware/env_sensors.py"""
import argparse, asyncio, json, os, random, sys
try:
    import httpx
except ImportError:
    sys.exit("pip install httpx")

async def post(backend, payload):
    async with httpx.AsyncClient(timeout=10) as c:
        await c.post(f"{backend.rstrip('/')}/api/hardware/events", json=payload)

async def run(backend):
    while True:
        temp = round(random.uniform(20, 45), 1)
        humidity = round(random.uniform(30, 90), 1)
        smoke = random.random() < 0.05
        risk = "critical" if smoke or temp > 40 else "medium" if temp > 35 else "low"
        action = "smoke_detected" if smoke else "env_reading"
        await post(backend, {"device_type": "environment", "action": action, "device_name": "DHT22-Sensor",
                             "risk_level": risk, "metadata_json": json.dumps({"temp_c": temp, "humidity": humidity, "smoke": smoke})})
        print(f"[ENV] temp={temp}°C humidity={humidity}% smoke={smoke}")
        await asyncio.sleep(20)

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--backend", default=os.environ.get("CYBERGUARD_BACKEND", "http://localhost:8000"))
    asyncio.run(run(p.parse_args().backend))

if __name__ == "__main__":
    main()
