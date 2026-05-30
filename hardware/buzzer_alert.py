#!/usr/bin/env python3
"""H6 — Alert Buzzer (GPIO/simulated). Usage: python hardware/buzzer_alert.py"""
import argparse, asyncio, json, os, sys
try:
    import httpx
except ImportError:
    sys.exit("pip install httpx")

async def poll_and_buzz(backend):
    async with httpx.AsyncClient(timeout=10) as c:
        while True:
            try:
                r = await c.get(f"{backend.rstrip('/')}/api/threat/score")
                data = r.json()
                score = data.get("risk_score", 0)
                if score >= 45:
                    print(f"\a[BUZZER] ALERT! Risk score {score} — BEEP BEEP BEEP")
                    await c.post(f"{backend.rstrip('/')}/api/hardware/events", json={
                        "device_type": "buzzer", "action": "alarm_triggered", "device_name": "GPIO-Buzzer",
                        "risk_level": data.get("risk_level", "high"),
                        "metadata_json": json.dumps({"score": score}),
                    })
            except httpx.HTTPError:
                pass
            await asyncio.sleep(10)

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--backend", default=os.environ.get("CYBERGUARD_BACKEND", "http://localhost:8000"))
    print(f"Buzzer monitor → {args.backend}")
    asyncio.run(poll_and_buzz(args.backend))

if __name__ == "__main__":
    main()
