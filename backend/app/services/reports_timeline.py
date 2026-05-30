"""D2-D5 Reports & Timeline."""

import io
import json
from datetime import datetime, timezone

from sqlalchemy import select, union_all, literal

from app.database import SessionLocal
from app.models.extended import BlockedIP, MalwareScan, RansomwareEvent
from app.models.tables import Alert, HardwareEvent, SecurityEvent, USBEvent
from app.services.alert_service import send_email
from app.services.data_seeder import get_data_stats
from app.services.system_monitor import get_system_health
from app.services.threat_engine import calculate_threat_score


async def build_timeline(limit: int = 100) -> list[dict]:
    events: list[dict] = []

    async with SessionLocal() as db:
        for model, etype, title_fn in [
            (SecurityEvent, "security", lambda x: x.message[:80]),
            (Alert, "alert", lambda x: x.title),
            (USBEvent, "usb", lambda x: f"USB {x.action}: {x.product}"),
            (HardwareEvent, "hardware", lambda x: f"{x.device_type} {x.action}"),
            (MalwareScan, "malware", lambda x: f"Scan {x.filename}: {x.verdict}"),
            (RansomwareEvent, "ransomware", lambda x: f"Ransomware in {x.directory}"),
        ]:
            r = await db.execute(select(model).order_by(model.created_at.desc()).limit(30))
            for item in r.scalars():
                events.append({
                    "type": etype,
                    "title": title_fn(item),
                    "severity": getattr(item, "severity", None) or getattr(item, "risk_level", "info"),
                    "time": item.created_at.isoformat() if item.created_at else None,
                })

    events.sort(key=lambda x: x.get("time") or "", reverse=True)
    return events[:limit]


def generate_pdf_report() -> bytes:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import cm
    from reportlab.pdfgen import canvas

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    w, h = A4
    y = h - 2 * cm

    c.setFont("Helvetica-Bold", 18)
    c.drawString(2 * cm, y, "CyberGuard AI — Security Report")
    y -= 1 * cm
    c.setFont("Helvetica", 10)
    c.drawString(2 * cm, y, f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}")
    y -= 1.5 * cm

    health = get_system_health()
    threat = calculate_threat_score()

    sections = [
        ("System Health", [
            f"CPU: {health['cpu']['percent']}%",
            f"RAM: {health['ram']['percent']}% ({health['ram']['used_gb']} GB)",
            f"Disk: {health['disk']['percent']}%",
        ]),
        ("Threat Assessment", [
            f"Risk Score: {threat['risk_score']}/100",
            f"Risk Level: {threat['risk_level'].upper()}",
        ] + [f"  - {f['factor']}: {f['detail']}" for f in threat.get("factors", [])]),
        ("Recommendations", [
            "Enable firewall (UFW/nftables)",
            "Use unique passwords with vault",
            "Monitor file integrity weekly",
            "Block suspicious IPs automatically",
        ]),
    ]

    for title, lines in sections:
        c.setFont("Helvetica-Bold", 12)
        c.drawString(2 * cm, y, title)
        y -= 0.7 * cm
        c.setFont("Helvetica", 10)
        for line in lines:
            c.drawString(2.5 * cm, y, line)
            y -= 0.5 * cm
        y -= 0.5 * cm

    c.showPage()
    c.save()
    return buf.getvalue()


async def send_daily_digest() -> dict:
    stats = await get_data_stats()
    threat = calculate_threat_score()
    health = get_system_health()
    body = f"""CyberGuard AI Daily Security Digest
Date: {datetime.now(timezone.utc).strftime('%Y-%m-%d')}

Risk Score: {threat['risk_score']}/100 ({threat['risk_level']})
CPU: {health['cpu']['percent']}% | RAM: {health['ram']['percent']}%

Database Records: {sum(stats.values())}
Alerts: {stats.get('alerts', 0)}
Security Events: {stats.get('security_events', 0)}

— CyberGuard AI Automated Report
"""
    sent = await send_email("Daily Security Digest", body, "info")
    return {"sent": sent, "preview": body[:300]}
