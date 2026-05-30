from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.tables import (
    Alert, ChatMessage, HardwareEvent, LogEntry, NetworkRecord,
    SecurityEvent, SystemMetric, ThreatIntelRecord, ThreatSnapshot, USBEvent,
)
from app.schemas.api import (
    ChatRequest, ChatResponse, HardwareEventIn, IntelCVERequest,
    IntelEmailRequest, IntelIPRequest, SeedRequest, SimulateRequest, USBEventIn,
)
from app.services.ai_assistant import analyze_logs, chat
from app.services.attack_simulator import list_simulations, run_simulation
from app.services.data_seeder import get_data_stats, seed_demo_data
from app.services.integrations import (
    check_abuseipdb, check_cve, check_hibp_email, security_onion_status,
    virustotal_check_hash, wazuh_status,
)
from app.services.log_ingestion import ingest_logs
from app.services.monitor_worker import get_live_snapshot
from app.services.network_monitor import get_network_overview
from app.services.security_monitor import (
    get_failed_login_attempts, get_firewall_status, get_open_ports,
    get_running_processes, get_security_overview,
)
from app.services.system_monitor import get_detailed_metrics, get_system_health
from app.services.threat_engine import calculate_threat_score

router = APIRouter(prefix="/api")


@router.get("/health")
async def health():
    return {"status": "ok", "service": "CyberGuard AI"}


@router.get("/system/status")
async def system_status(db: AsyncSession = Depends(get_db)):
    """Full connection status — backend, database, data counts."""
    try:
        stats = await get_data_stats()
        total = sum(stats.values())
        db_ok = True
    except Exception as exc:
        stats = {}
        total = 0
        db_ok = False
        return {"backend": True, "database": False, "error": str(exc), "total_records": 0}

    return {
        "backend": True,
        "database": db_ok,
        "total_records": total,
        "stats": stats,
        "services": {
            "metrics_collector": True,
            "log_ingestion": True,
            "network_monitor": True,
            "threat_engine": True,
            "websocket": True,
        },
    }


@router.get("/data/stats")
async def data_stats():
    return await get_data_stats()


@router.post("/data/seed")
async def seed_data(body: SeedRequest):
    return await seed_demo_data(days=body.days, clear_existing=body.clear_existing)


# ── Metrics ──

@router.get("/metrics/current")
async def metrics_current():
    return get_system_health()


@router.get("/metrics/detailed")
async def metrics_detailed():
    """Grafana-style full system metrics snapshot."""
    return get_detailed_metrics()


@router.get("/metrics/history")
async def metrics_history(limit: int = 500, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(SystemMetric).order_by(SystemMetric.created_at.desc()).limit(limit))
    rows = list(reversed(result.scalars().all()))
    return [{"cpu": r.cpu_percent, "ram": r.ram_percent, "disk": r.disk_percent,
             "time": r.created_at.isoformat() if r.created_at else None} for r in rows]


# ── Security ──

@router.get("/security/overview")
async def security_overview():
    return get_security_overview()


@router.get("/security/failed-logins")
async def failed_logins():
    return get_failed_login_attempts()


@router.get("/security/ports")
async def open_ports():
    return get_open_ports()


@router.get("/security/processes")
async def processes():
    return get_running_processes()


@router.get("/security/firewall")
async def firewall():
    return get_firewall_status()


@router.get("/security/events")
async def security_events(limit: int = 100, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(SecurityEvent).order_by(SecurityEvent.created_at.desc()).limit(limit))
    return [{"id": e.id, "event_type": e.event_type, "severity": e.severity, "source": e.source,
             "message": e.message, "created_at": e.created_at.isoformat() if e.created_at else None}
            for e in result.scalars()]


# ── Logs (Option B) ──

@router.get("/logs")
async def list_logs(limit: int = 100, source: str = "", level: str = "", db: AsyncSession = Depends(get_db)):
    q = select(LogEntry).order_by(LogEntry.created_at.desc()).limit(limit)
    if source:
        q = q.where(LogEntry.source == source)
    if level:
        q = q.where(LogEntry.level == level)
    result = await db.execute(q)
    return [{"id": l.id, "source": l.source, "level": l.level, "message": l.message,
             "created_at": l.created_at.isoformat() if l.created_at else None} for l in result.scalars()]


@router.post("/logs/ingest")
async def trigger_log_ingest():
    count = await ingest_logs()
    return {"ingested": count}


# ── Network (Option E) ──

@router.get("/network/overview")
async def network_overview():
    return get_network_overview()


@router.get("/network/history")
async def network_history(limit: int = 100, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(NetworkRecord).order_by(NetworkRecord.created_at.desc()).limit(limit))
    return [{"local": r.local_addr, "remote": r.remote_addr, "status": r.status, "process": r.process,
             "suspicious": bool(r.suspicious), "created_at": r.created_at.isoformat() if r.created_at else None}
            for r in result.scalars()]


# ── Threat ──

@router.get("/threat/score")
async def threat_score():
    return calculate_threat_score()


@router.get("/threat/history")
async def threat_history(limit: int = 100, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(ThreatSnapshot).order_by(ThreatSnapshot.created_at.desc()).limit(limit))
    rows = list(reversed(result.scalars().all()))
    return [{"score": r.risk_score, "level": r.risk_level,
             "time": r.created_at.isoformat() if r.created_at else None} for r in rows]


# ── AI ──

@router.post("/ai/chat", response_model=ChatResponse)
async def ai_chat(body: ChatRequest, db: AsyncSession = Depends(get_db)):
    result = await chat(body.question)
    db.add(ChatMessage(role="user", content=body.question))
    db.add(ChatMessage(role="assistant", content=result["answer"], context_used=result.get("context_used", "")))
    await db.commit()
    return result


@router.post("/ai/analyze-logs")
async def ai_analyze_logs():
    return await analyze_logs()


# ── Alerts ──

@router.get("/alerts")
async def list_alerts(limit: int = 100, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Alert).order_by(Alert.created_at.desc()).limit(limit))
    return [{"id": a.id, "title": a.title, "message": a.message, "severity": a.severity,
             "category": a.category, "acknowledged": a.acknowledged,
             "created_at": a.created_at.isoformat() if a.created_at else None} for a in result.scalars()]


# ── USB (Option F) ──

@router.post("/usb/events")
async def register_usb_event(body: USBEventIn, db: AsyncSession = Depends(get_db)):
    event = USBEvent(**body.model_dump())
    db.add(event)
    if body.risk_level in {"high", "critical"}:
        db.add(Alert(title=f"USB Alert: {body.product}",
                     message=body.ai_analysis or f"Unknown USB: {body.vendor} {body.product}",
                     severity=body.risk_level, category="usb"))
    await db.commit()
    return {"status": "recorded", "risk_level": body.risk_level}


@router.get("/usb/events")
async def usb_events(limit: int = 50, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(USBEvent).order_by(USBEvent.created_at.desc()).limit(limit))
    return [{"id": e.id, "action": e.action, "vendor": e.vendor, "product": e.product,
             "serial": e.serial, "risk_score": e.risk_score, "risk_level": e.risk_level,
             "ai_analysis": e.ai_analysis, "created_at": e.created_at.isoformat() if e.created_at else None}
            for e in result.scalars()]


# ── Hardware (Option F) ──

@router.post("/hardware/events")
async def register_hardware_event(body: HardwareEventIn, db: AsyncSession = Depends(get_db)):
    event = HardwareEvent(**body.model_dump())
    db.add(event)
    if body.risk_level in {"high", "critical"}:
        db.add(Alert(title=f"Hardware Alert: {body.device_name}",
                     message=f"{body.device_type} — {body.action}", severity=body.risk_level, category="hardware"))
    await db.commit()
    return {"status": "recorded"}


@router.get("/hardware/events")
async def hardware_events(limit: int = 50, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(HardwareEvent).order_by(HardwareEvent.created_at.desc()).limit(limit))
    return [{"id": e.id, "device_type": e.device_type, "action": e.action, "device_name": e.device_name,
             "risk_level": e.risk_level, "metadata_json": e.metadata_json,
             "created_at": e.created_at.isoformat() if e.created_at else None} for e in result.scalars()]


# ── Simulator (Option C) ──

@router.get("/simulator/attacks")
async def simulator_list():
    return list_simulations()


@router.post("/simulator/run")
async def simulator_run(body: SimulateRequest):
    return await run_simulation(body.attack_type)


# ── Threat Intel (Option D) ──

@router.post("/intel/ip")
async def intel_ip(body: IntelIPRequest):
    return await check_abuseipdb(body.ip)


@router.post("/intel/email")
async def intel_email(body: IntelEmailRequest):
    return await check_hibp_email(body.email)


@router.post("/intel/cve")
async def intel_cve(body: IntelCVERequest):
    return await check_cve(body.cve_id)


@router.get("/intel/history")
async def intel_history(limit: int = 50, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(ThreatIntelRecord).order_by(ThreatIntelRecord.created_at.desc()).limit(limit))
    return [{"id": r.id, "type": r.intel_type, "query": r.query, "severity": r.severity,
             "result": r.result_json, "created_at": r.created_at.isoformat() if r.created_at else None}
            for r in result.scalars()]


@router.get("/integrations/wazuh")
async def integration_wazuh():
    return await wazuh_status()


@router.get("/integrations/security-onion")
async def integration_security_onion():
    return security_onion_status()


@router.get("/integrations/virustotal/{file_hash}")
async def integration_virustotal(file_hash: str):
    return await virustotal_check_hash(file_hash)


@router.get("/dashboard/live")
async def dashboard_live():
    return await get_live_snapshot()
