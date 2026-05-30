"""Option A — Demo data seeder for rich dashboard history."""

import json
import random
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, func, select

from app.database import SessionLocal
from app.models.tables import (
    Alert,
    HardwareEvent,
    LogEntry,
    NetworkRecord,
    SecurityEvent,
    SystemMetric,
    ThreatIntelRecord,
    ThreatSnapshot,
    USBEvent,
)

ATTACKER_IPS = [
    "185.220.101.45", "103.152.112.162", "45.155.205.233",
    "192.168.1.105", "10.0.0.55", "203.0.113.42", "198.51.100.77",
]
USERS = ["root", "admin", "ubuntu", "deploy", "test", "oracle"]
USB_DEVICES = [
    ("046d", "Logitech Keyboard", "low"),
    ("0781", "SanDisk Ultra", "low"),
    ("9999", "Unknown HID Device", "high"),
    ("1337", "Rubber Ducky", "critical"),
    ("abcd", "Generic Flash Drive", "medium"),
]
LOG_SOURCES = ["auth.log", "syslog", "journalctl", "kern.log", "nginx", "sshd"]
EVENT_TYPES = [
    ("failed_login", "high", "SSH brute force from {ip}"),
    ("port_scan", "medium", "Port scan detected from {ip}"),
    ("firewall_block", "low", "UFW blocked connection from {ip}"),
    ("suspicious_process", "high", "Unknown process spawned: /tmp/.xmrig"),
    ("privilege_escalation", "critical", "sudo attempt by unauthorized user {user}"),
    ("malware_signature", "critical", "Malware pattern matched in /var/tmp/payload.sh"),
]


async def get_data_stats() -> dict:
    async with SessionLocal() as db:
        counts = {}
        for name, model in [
            ("metrics", SystemMetric),
            ("security_events", SecurityEvent),
            ("alerts", Alert),
            ("logs", LogEntry),
            ("network", NetworkRecord),
            ("usb", USBEvent),
            ("hardware", HardwareEvent),
            ("threat_snapshots", ThreatSnapshot),
            ("threat_intel", ThreatIntelRecord),
        ]:
            result = await db.execute(select(func.count()).select_from(model))
            counts[name] = result.scalar() or 0
    return counts


async def seed_demo_data(days: int = 30, clear_existing: bool = False) -> dict:
    if clear_existing:
        async with SessionLocal() as db:
            for model in [SystemMetric, SecurityEvent, Alert, LogEntry, NetworkRecord,
                          USBEvent, HardwareEvent, ThreatSnapshot, ThreatIntelRecord]:
                await db.execute(delete(model))
            await db.commit()

    now = datetime.now(timezone.utc)
    random.seed(42)
    stats = {"metrics": 0, "events": 0, "alerts": 0, "logs": 0, "network": 0,
             "usb": 0, "hardware": 0, "threats": 0, "intel": 0}

    async with SessionLocal() as db:
        # System metrics — every 15 min for N days (~2880 points for 30 days)
        interval_min = 15
        points = (days * 24 * 60) // interval_min
        for i in range(points):
            ts = now - timedelta(minutes=interval_min * (points - i))
            hour = ts.hour
            base_cpu = 25 + 15 * abs(12 - hour) / 12
            spike = random.random()
            cpu = min(99, base_cpu + (40 if spike > 0.95 else 0) + random.uniform(-5, 10))
            ram = min(95, 55 + random.uniform(-10, 20) + (15 if spike > 0.92 else 0))
            disk = min(98, 33 + i * 0.01 + random.uniform(-1, 2))
            db.add(SystemMetric(
                cpu_percent=round(cpu, 1), ram_percent=round(ram, 1),
                ram_used_gb=round(ram * 0.08, 2), disk_percent=round(disk, 1),
                disk_used_gb=round(disk * 2.3, 2),
                created_at=ts,
            ))
            stats["metrics"] += 1

        # Security events — ~500
        for i in range(500):
            ts = now - timedelta(hours=random.randint(1, days * 24))
            etype, sev, tmpl = random.choice(EVENT_TYPES)
            ip = random.choice(ATTACKER_IPS)
            user = random.choice(USERS)
            db.add(SecurityEvent(
                event_type=etype, severity=sev, source=random.choice(LOG_SOURCES),
                message=tmpl.format(ip=ip, user=user),
                metadata_json=json.dumps({"ip": ip, "user": user}),
                created_at=ts,
            ))
            stats["events"] += 1

        # Alerts — ~150
        alert_titles = [
            "Brute Force Attack Detected", "Unknown USB Device", "Port 4444 Open",
            "Firewall Disabled", "Suspicious Outbound Traffic", "Motion Detected — Camera 1",
            "CVE Vulnerability Found", "Malicious IP Blocked", "GPIO Door Sensor Triggered",
        ]
        for i in range(150):
            ts = now - timedelta(hours=random.randint(1, days * 24))
            sev = random.choice(["low", "medium", "high", "critical"])
            db.add(Alert(
                title=random.choice(alert_titles),
                message=f"Automated detection event #{i + 1} — severity {sev}",
                severity=sev, category=random.choice(["threat", "usb", "network", "hardware", "cve"]),
                created_at=ts,
            ))
            stats["alerts"] += 1

        # Log entries — ~2000
        log_levels = ["INFO", "WARNING", "ERROR", "CRITICAL"]
        log_msgs = [
            "Accepted publickey for ubuntu from {ip}",
            "Failed password for invalid user {user} from {ip} port 22",
            "Connection closed by {ip} [preauth]",
            "UFW BLOCK IN=eth0 SRC={ip} DST=192.168.1.10",
            "Suspicious DNS query: malware-c2.example.com",
            "Process anomaly: high CPU by unknown binary",
        ]
        for i in range(2000):
            ts = now - timedelta(minutes=random.randint(1, days * 24 * 60))
            ip = random.choice(ATTACKER_IPS)
            user = random.choice(USERS)
            db.add(LogEntry(
                source=random.choice(LOG_SOURCES),
                level=random.choice(log_levels),
                message=random.choice(log_msgs).format(ip=ip, user=user),
                raw_line=f"[{ts.isoformat()}] sample log line {i}",
                created_at=ts,
            ))
            stats["logs"] += 1

        # Network records — ~800
        suspicious_ports = [4444, 5555, 31337, 6666, 9001]
        procs = ["sshd", "nginx", "python3", "chrome", "unknown", "xmrig", "curl"]
        for i in range(800):
            ts = now - timedelta(minutes=random.randint(1, days * 24 * 60))
            port = random.choice([22, 80, 443, 5433, 8000, 5173] + suspicious_ports)
            ip = random.choice(ATTACKER_IPS + ["8.8.8.8", "1.1.1.1"])
            susp = 1 if port in suspicious_ports else 0
            db.add(NetworkRecord(
                local_addr=f"0.0.0.0:{port}", remote_addr=f"{ip}:{random.randint(1024, 65535)}",
                status=random.choice(["ESTABLISHED", "LISTEN", "TIME_WAIT"]),
                protocol="tcp", process=random.choice(procs), pid=random.randint(1000, 65000),
                bytes_sent=random.randint(1000, 5000000), bytes_recv=random.randint(1000, 5000000),
                suspicious=susp, created_at=ts,
            ))
            stats["network"] += 1

        # USB events — ~80
        for i in range(80):
            ts = now - timedelta(hours=random.randint(1, days * 24))
            vendor, product, risk = random.choice(USB_DEVICES)
            score = {"low": 10, "medium": 40, "high": 70, "critical": 95}[risk]
            db.add(USBEvent(
                action=random.choice(["add", "remove"]),
                vendor=vendor, product=product, serial=f"SN{random.randint(1000, 9999)}",
                device_path=f"/dev/sd{chr(97 + i % 5)}",
                risk_score=score, risk_level=risk,
                ai_analysis=f"Device risk assessed as {risk}",
                created_at=ts,
            ))
            stats["usb"] += 1

        # Hardware events — camera + gpio — ~120
        hw_events = [
            ("camera", "motion_detected", "Webcam-0", "medium"),
            ("camera", "unauthorized_access", "Webcam-0", "high"),
            ("gpio", "door_opened", "GPIO-Pin-17", "medium"),
            ("gpio", "window_breach", "GPIO-Pin-27", "critical"),
            ("gpio", "motion_sensor", "PIR-Sensor-1", "low"),
        ]
        for i in range(120):
            ts = now - timedelta(hours=random.randint(1, days * 24))
            dtype, action, name, risk = random.choice(hw_events)
            db.add(HardwareEvent(
                device_type=dtype, action=action, device_name=name, risk_level=risk,
                metadata_json=json.dumps({"zone": random.choice(["front", "back", "office"])}),
                created_at=ts,
            ))
            stats["hardware"] += 1

        # Threat snapshots — every hour
        for h in range(days * 24):
            ts = now - timedelta(hours=days * 24 - h)
            score = int(min(100, max(5, 20 + random.gauss(0, 15) + (20 if h % 48 == 0 else 0))))
            level = "critical" if score >= 70 else "high" if score >= 45 else "medium" if score >= 20 else "low"
            db.add(ThreatSnapshot(
                risk_score=score, risk_level=level,
                factors_json=json.dumps([{"factor": "composite", "points": score}]),
                created_at=ts,
            ))
            stats["threats"] += 1

        # Threat intel records — ~50
        for i in range(50):
            ts = now - timedelta(days=random.randint(1, days))
            db.add(ThreatIntelRecord(
                intel_type=random.choice(["abuseipdb", "cve", "hibp", "virustotal"]),
                query=random.choice(ATTACKER_IPS + ["CVE-2024-3400", "test@example.com"]),
                result_json=json.dumps({"malicious": random.choice([True, False]), "score": random.randint(0, 100)}),
                severity=random.choice(["info", "medium", "high"]),
                created_at=ts,
            ))
            stats["intel"] += 1

        await db.commit()

    return {"status": "seeded", "days": days, "counts": stats}
