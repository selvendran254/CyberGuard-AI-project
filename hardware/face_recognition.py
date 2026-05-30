#!/usr/bin/env python3
"""H2 — Face Recognition. Usage: python hardware/face_recognition.py [--simulate]"""
import argparse, asyncio, json, os, sys
try:
    import httpx
except ImportError:
    sys.exit("pip install httpx")

KNOWN_FACES = {"authorized_user", "admin"}

async def post(backend, payload):
    async with httpx.AsyncClient(timeout=10) as c:
        await c.post(f"{backend.rstrip('/')}/api/hardware/events", json=payload)

async def simulate(backend):
    faces = [("authorized_user", "low"), ("unknown_person", "high"), ("authorized_user", "low")]
    i = 0
    while True:
        name, risk = faces[i % len(faces)]
        action = "face_recognized" if name in KNOWN_FACES else "unauthorized_face"
        await post(backend, {"device_type": "face", "action": action, "device_name": "Camera-Face-0",
                             "risk_level": risk, "metadata_json": json.dumps({"identity": name})})
        print(f"[FACE] {name} — {action}")
        i += 1
        await asyncio.sleep(30)

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--backend", default=os.environ.get("CYBERGUARD_BACKEND", "http://localhost:8000"))
    p.add_argument("--simulate", action="store_true")
    args = p.parse_args()
    print(f"Face Recognition → {args.backend}")
    asyncio.run(simulate(args.backend))

if __name__ == "__main__":
    main()
