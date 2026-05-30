"""Background monitoring — persists metrics, events, alerts."""

import asyncio
import hashlib

from sqlalchemy import func, select

from app.config import settings
from app.database import SessionLocal
from app.models.tables import Alert, HardwareEvent, SecurityEvent, SystemMetric, ThreatSnapshot, USBEvent
from app.services.alert_service import dispatch_alert
from app.services.network_monitor import get_network_overview, store_network_snapshot
from app.services.security_monitor import get_security_overview, security_events_from_overview
from app.services.system_monitor import get_system_health
from app.services.threat_engine import calculate_threat_score

_last_alert_keys: set[str] = set()
_recent_event_hashes: set[str] = set()


def _event_hash(ev: dict) -> str:
    raw = f"{ev['event_type']}:{ev['message']}"
    return hashlib.md5(raw.encode()).hexdigest()


async def _store_metric() -> None:
    health = get_system_health()
    async with SessionLocal() as db:
        db.add(SystemMetric(
            cpu_percent=health["cpu"]["percent"],
            ram_percent=health["ram"]["percent"],
            ram_used_gb=health["ram"]["used_gb"],
            disk_percent=health["disk"]["percent"],
            disk_used_gb=health["disk"]["used_gb"],
        ))
        await db.commit()


async def _store_security_events() -> None:
    global _recent_event_hashes
    overview = get_security_overview()
    events = security_events_from_overview(overview)
    if not events:
        return

    new_events = []
    for ev in events:
        h = _event_hash(ev)
        if h not in _recent_event_hashes:
            _recent_event_hashes.add(h)
            new_events.append(ev)

    if len(_recent_event_hashes) > 200:
        _recent_event_hashes = set(list(_recent_event_hashes)[-100:])

    if not new_events:
        return

    async with SessionLocal() as db:
        for ev in new_events:
            db.add(SecurityEvent(**ev))
        await db.commit()


async def _store_threat_and_alert() -> None:
    global _last_alert_keys

    async with SessionLocal() as db:
        usb_high = await db.scalar(
            select(func.count()).select_from(USBEvent).where(USBEvent.risk_level.in_(["high", "critical"]))
        ) or 0
        hw_crit = await db.scalar(
            select(func.count()).select_from(HardwareEvent).where(HardwareEvent.risk_level.in_(["high", "critical"]))
        ) or 0

    threat = calculate_threat_score(usb_high_risk_count=usb_high, hardware_critical_count=hw_crit)

    async with SessionLocal() as db:
        db.add(ThreatSnapshot(
            risk_score=threat["risk_score"],
            risk_level=threat["risk_level"],
            factors_json=threat["factors_json"],
        ))
        await db.commit()

    if threat["risk_score"] >= 45:
        key = f"{threat['risk_level']}:{threat['risk_score'] // 10}"
        if key not in _last_alert_keys:
            _last_alert_keys.add(key)
            title = f"Threat level elevated: {threat['risk_level'].upper()}"
            message = f"Risk score {threat['risk_score']}/100. Factors: {', '.join(f['factor'] for f in threat['factors'][:3])}"
            async with SessionLocal() as db:
                db.add(Alert(title=title, message=message, severity=threat["risk_level"], category="threat"))
                await db.commit()
            await dispatch_alert(title, message, threat["risk_level"], "threat")


async def metrics_loop() -> None:
    while True:
        try:
            await _store_metric()
        except Exception:
            pass
        await asyncio.sleep(settings.metrics_interval_sec)


async def security_loop() -> None:
    while True:
        try:
            await _store_security_events()
            await _store_threat_and_alert()
        except Exception:
            pass
        await asyncio.sleep(settings.threat_poll_interval_sec)


async def network_loop() -> None:
    while True:
        try:
            await store_network_snapshot()
        except Exception:
            pass
        await asyncio.sleep(settings.network_poll_interval_sec)


async def get_live_snapshot() -> dict:
    health = get_system_health()
    security = get_security_overview()
    network = get_network_overview()

    async with SessionLocal() as db:
        usb_high = await db.scalar(
            select(func.count()).select_from(USBEvent).where(USBEvent.risk_level.in_(["high", "critical"]))
        ) or 0
        hw_crit = await db.scalar(
            select(func.count()).select_from(HardwareEvent).where(HardwareEvent.risk_level.in_(["high", "critical"]))
        ) or 0
        threat = calculate_threat_score(usb_high_risk_count=usb_high, hardware_critical_count=hw_crit)

        result = await db.execute(select(Alert).order_by(Alert.created_at.desc()).limit(10))
        alerts = [
            {
                "id": a.id, "title": a.title, "message": a.message,
                "severity": a.severity, "category": a.category,
                "created_at": a.created_at.isoformat() if a.created_at else None,
            }
            for a in result.scalars()
        ]

        stats = {}
        for name, model in [
            ("metrics", SystemMetric), ("security_events", SecurityEvent),
            ("alerts", Alert), ("usb", USBEvent), ("hardware", HardwareEvent),
        ]:
            stats[name] = await db.scalar(select(func.count()).select_from(model)) or 0

    return {
        "system": health,
        "security": security,
        "network": network,
        "threat": threat,
        "alerts": alerts,
        "data_stats": stats,
    }
