#!/usr/bin/env python3
"""H5 — Raspberry Pi SOC Node status reporter. Usage: python hardware/pi_node.py"""
import argparse, asyncio, json, os, platform, sys
try:
    import httpx, psutil
except ImportError:
    sys.exit("pip install httpx psutil")

async def post(backend, payload):
    async with httpx.AsyncClient(timeout=10) as c:
        await c.post(f"{backend.rstrip('/')}/api/hardware/events", json=payload)

async def run(backend):
    while True:
        meta = {
            "hostname": platform.node(), "cpu": psutil.cpu_percent(),
            "ram": psutil.virtual_memory().percent, "platform": platform.system(),
            "pi_node": True,
        }
        risk = "high" if meta["cpu"] > 90 else "low"
        await post(backend, {"device_type": "pi_node", "action": "heartbeat", "device_name": platform.node(),
                             "risk_level": risk, "metadata_json": json.dumps(meta)})
        print(f"[PI] heartbeat cpu={meta['cpu']}%")
        await asyncio.sleep(15)

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--backend", default=os.environ.get("CYBERGUARD_BACKEND", "http://localhost:8000"))
    asyncio.run(run(p.parse_args().backend))

if __name__ == "__main__":
    main()
