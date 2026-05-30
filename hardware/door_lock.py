#!/usr/bin/env python3
"""H3 — Smart Door Lock. Usage: python hardware/door_lock.py [--simulate]"""
import argparse, asyncio, json, os, sys
try:
    import httpx
except ImportError:
    sys.exit("pip install httpx")

async def post(backend, payload):
    async with httpx.AsyncClient(timeout=10) as c:
        await c.post(f"{backend.rstrip('/')}/api/hardware/events", json=payload)

async def simulate(backend):
    events = [("door_unlocked", "low"), ("door_opened", "medium"), ("door_forced", "critical"), ("door_locked", "low")]
    i = 0
    while True:
        action, risk = events[i % len(events)]
        await post(backend, {"device_type": "door_lock", "action": action, "device_name": "SmartLock-1",
                             "risk_level": risk, "metadata_json": json.dumps({"relay": "GPIO-22"})})
        print(f"[DOOR] {action}")
        i += 1
        await asyncio.sleep(35)

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--backend", default=os.environ.get("CYBERGUARD_BACKEND", "http://localhost:8000"))
    args = p.parse_args()
    asyncio.run(simulate(args.backend))

if __name__ == "__main__":
    main()
