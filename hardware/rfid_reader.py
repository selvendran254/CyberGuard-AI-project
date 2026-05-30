#!/usr/bin/env python3
"""H1 — RFID Access Control. Usage: python hardware/rfid_reader.py [--simulate]"""
import argparse, asyncio, json, os, sys
try:
    import httpx
except ImportError:
    sys.exit("pip install httpx")

async def post(backend, payload):
    async with httpx.AsyncClient(timeout=10) as c:
        await c.post(f"{backend.rstrip('/')}/api/hardware/events", json=payload)

async def simulate(backend):
    cards = [("A1B2C3", "authorized", "low"), ("DEADBE", "unknown", "high"), ("FF00FF", "unauthorized", "critical")]
    i = 0
    while True:
        uid, status, risk = cards[i % len(cards)]
        await post(backend, {"device_type": "rfid", "action": f"card_{status}", "device_name": f"RFID-{uid}",
                             "risk_level": risk, "metadata_json": json.dumps({"uid": uid})})
        print(f"[RFID] Card {uid} — {status}")
        i += 1
        await asyncio.sleep(25)

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--backend", default=os.environ.get("CYBERGUARD_BACKEND", "http://localhost:8000"))
    p.add_argument("--simulate", action="store_true")
    args = p.parse_args()
    print(f"RFID Reader → {args.backend}")
    asyncio.run(simulate(args.backend))

if __name__ == "__main__":
    main()
