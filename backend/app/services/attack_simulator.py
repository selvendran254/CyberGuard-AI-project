"""Option C — Attack simulator for live demos."""

import json
import random
from datetime import datetime, timezone

from app.database import SessionLocal
from app.models.tables import Alert, HardwareEvent, LogEntry, NetworkRecord, SecurityEvent, ThreatSnapshot, USBEvent
from app.services.alert_service import dispatch_alert

SIMULATED_ATTACKS = {
    "brute_force": {
        "title": "Simulated SSH Brute Force",
        "events": 5,
        "severity": "high",
    },
    "port_scan": {
        "title": "Simulated Port Scan",
        "events": 3,
        "severity": "medium",
    },
    "usb_attack": {
        "title": "Simulated BadUSB Insert",
        "events": 1,
        "severity": "critical",
    },
    "malware": {
        "title": "Simulated Malware Process",
        "events": 1,
        "severity": "critical",
    },
    "data_exfil": {
        "title": "Simulated Data Exfiltration",
        "events": 2,
        "severity": "high",
    },
    "camera_intrusion": {
        "title": "Simulated Camera Intrusion",
        "events": 1,
        "severity": "high",
    },
    "gpio_breach": {
        "title": "Simulated GPIO Door Breach",
        "events": 1,
        "severity": "critical",
    },
}

ATTACKER_IPS = ["185.220.101.45", "103.152.112.162", "45.155.205.233"]


async def run_simulation(attack_type: str) -> dict:
    if attack_type not in SIMULATED_ATTACKS:
        return {"error": f"Unknown attack type. Choose from: {list(SIMULATED_ATTACKS.keys())}"}

    meta = SIMULATED_ATTACKS[attack_type]
    now = datetime.now(timezone.utc)
    created = {"events": 0, "alerts": 0, "logs": 0, "network": 0, "usb": 0, "hardware": 0}
    risk_score = 0

    async with SessionLocal() as db:
        if attack_type == "brute_force":
            for i in range(meta["events"]):
                ip = random.choice(ATTACKER_IPS)
                db.add(SecurityEvent(
                    event_type="failed_login", severity="high", source="simulator",
                    message=f"[SIM] Failed password for root from {ip} port 22",
                    metadata_json=json.dumps({"ip": ip, "simulated": True}),
                    created_at=now,
                ))
                db.add(LogEntry(
                    source="simulator", level="CRITICAL",
                    message=f"Failed password for root from {ip}",
                    raw_line=f"[SIM] sshd: Failed password from {ip}",
                    created_at=now,
                ))
                created["events"] += 1
                created["logs"] += 1
            risk_score = 55

        elif attack_type == "port_scan":
            ports = [22, 80, 443, 3306, 5432, 8080, 4444]
            ip = random.choice(ATTACKER_IPS)
            for port in ports[:meta["events"] + 2]:
                db.add(NetworkRecord(
                    local_addr=f"0.0.0.0:{port}", remote_addr=f"{ip}:{random.randint(40000, 50000)}",
                    status="SYN_RECV", protocol="tcp", process="unknown", pid=0,
                    suspicious=1 if port == 4444 else 0, created_at=now,
                ))
                created["network"] += 1
            db.add(SecurityEvent(
                event_type="port_scan", severity="medium", source="simulator",
                message=f"[SIM] Port scan from {ip} across {len(ports)} ports",
                metadata_json=json.dumps({"ip": ip}), created_at=now,
            ))
            created["events"] += 1
            risk_score = 40

        elif attack_type == "usb_attack":
            db.add(USBEvent(
                action="add", vendor="1337", product="Rubber Ducky", serial="ATTACK001",
                device_path="/dev/sdb", risk_score=95, risk_level="critical",
                ai_analysis="[SIM] Known BadUSB signature — HID injection device detected",
                created_at=now,
            ))
            created["usb"] += 1
            risk_score = 85

        elif attack_type == "malware":
            db.add(SecurityEvent(
                event_type="suspicious_process", severity="critical", source="simulator",
                message="[SIM] Unknown process /tmp/.xmrig using 89% CPU — possible cryptominer",
                metadata_json=json.dumps({"path": "/tmp/.xmrig"}), created_at=now,
            ))
            db.add(NetworkRecord(
                local_addr="192.168.1.10:45678", remote_addr="45.155.205.233:3333",
                status="ESTABLISHED", protocol="tcp", process="xmrig", pid=99999,
                bytes_sent=50000000, bytes_recv=100000, suspicious=1, created_at=now,
            ))
            created["events"] += 1
            created["network"] += 1
            risk_score = 75

        elif attack_type == "data_exfil":
            ip = random.choice(ATTACKER_IPS)
            for _ in range(meta["events"]):
                db.add(NetworkRecord(
                    local_addr="192.168.1.10:443", remote_addr=f"{ip}:8443",
                    status="ESTABLISHED", protocol="tcp", process="curl", pid=12345,
                    bytes_sent=150000000, bytes_recv=5000, suspicious=1, created_at=now,
                ))
                created["network"] += 1
            db.add(SecurityEvent(
                event_type="data_exfiltration", severity="high", source="simulator",
                message=f"[SIM] Large outbound transfer to {ip} — possible data exfiltration",
                metadata_json=json.dumps({"ip": ip, "bytes": 150000000}), created_at=now,
            ))
            created["events"] += 1
            risk_score = 65

        elif attack_type == "camera_intrusion":
            db.add(HardwareEvent(
                device_type="camera", action="unauthorized_access", device_name="Webcam-0",
                risk_level="high",
                metadata_json=json.dumps({"simulated": True, "motion_pixels": 45000}),
                created_at=now,
            ))
            created["hardware"] += 1
            risk_score = 60

        elif attack_type == "gpio_breach":
            db.add(HardwareEvent(
                device_type="gpio", action="door_forced", device_name="GPIO-Pin-17",
                risk_level="critical",
                metadata_json=json.dumps({"simulated": True, "sensor": "magnetic_door"}),
                created_at=now,
            ))
            created["hardware"] += 1
            risk_score = 80

        level = "critical" if risk_score >= 70 else "high" if risk_score >= 45 else "medium"
        db.add(ThreatSnapshot(
            risk_score=risk_score, risk_level=level,
            factors_json=json.dumps([{"factor": f"simulated_{attack_type}", "points": risk_score}]),
            created_at=now,
        ))
        db.add(Alert(
            title=meta["title"],
            message=f"Attack simulation triggered: {attack_type}. Review dashboard for details.",
            severity=meta["severity"], category="simulator", created_at=now,
        ))
        created["alerts"] += 1
        await db.commit()

    await dispatch_alert(meta["title"], f"Simulated attack: {attack_type}", meta["severity"], "simulator")

    return {
        "status": "simulated",
        "attack_type": attack_type,
        "risk_score": risk_score,
        "created": created,
    }


def list_simulations() -> dict:
    return {
        "available": [
            {"id": k, "title": v["title"], "severity": v["severity"]}
            for k, v in SIMULATED_ATTACKS.items()
        ]
    }
