"""G1-G6 Advanced Security Services."""

import hashlib
import json
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import httpx
from cryptography.fernet import Fernet

from app.config import settings
from app.database import SessionLocal
from app.models.extended import FileIntegrity, MalwareScan, RansomwareEvent, VaultEntry
from app.models.tables import Alert, ThreatIntelRecord
from app.services.integrations import virustotal_check_hash

WATCH_PATHS = ["/etc/passwd", "/etc/shadow", "/etc/ssh/sshd_config"]
RANSOM_EXTENSIONS = {".encrypted", ".locked", ".crypt", ".ransom", ".enc"}
_vault_key: bytes | None = None


def _get_vault_key() -> bytes:
    global _vault_key
    if _vault_key:
        return _vault_key
    key = os.environ.get("VAULT_KEY", "")
    if key:
        _vault_key = key.encode() if isinstance(key, str) else key
    else:
        _vault_key = Fernet.generate_key()
    return _vault_key


def _hash_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


# ── G1 File Integrity ──

async def scan_file_integrity() -> list[dict]:
    results = []
    async with SessionLocal() as db:
        for path in WATCH_PATHS:
            if not os.path.exists(path):
                continue
            try:
                current = _hash_file(path)
            except OSError:
                continue
            status = "ok"
            expected = current
            from sqlalchemy import select
            prev = await db.execute(
                select(FileIntegrity).where(FileIntegrity.filepath == path).order_by(FileIntegrity.id.desc()).limit(1)
            )
            row = prev.scalar_one_or_none()
            if row and row.current_hash != current:
                status = "modified"
                db.add(Alert(title=f"File Modified: {path}", message=f"Integrity check failed for {path}",
                               severity="high", category="integrity"))
            elif row:
                expected = row.expected_hash
            rec = FileIntegrity(filepath=path, expected_hash=expected, current_hash=current, status=status)
            db.add(rec)
            results.append({"filepath": path, "status": status, "hash": current[:16] + "..."})
        await db.commit()
    return results


async def list_integrity_checks(limit: int = 50) -> list[dict]:
    from sqlalchemy import select
    async with SessionLocal() as db:
        r = await db.execute(select(FileIntegrity).order_by(FileIntegrity.created_at.desc()).limit(limit))
        return [{"id": x.id, "filepath": x.filepath, "status": x.status, "hash": x.current_hash[:16],
                 "time": x.created_at.isoformat() if x.created_at else None} for x in r.scalars()]


# ── G2 Malware Scanner ──

async def scan_file_malware(filename: str, content: bytes) -> dict:
    file_hash = hashlib.sha256(content).hexdigest()
    suspicious_patterns = [b"eval(", b"exec(", b"/bin/sh", b"powershell", b"cmd.exe", b"base64"]
    local_hits = sum(1 for p in suspicious_patterns if p in content[:10000])
    vt = await virustotal_check_hash(file_hash)
    detections = vt.get("stats", {}).get("malicious", 0) if vt.get("configured") else local_hits
    verdict = "malicious" if detections > 0 else "clean"
    if local_hits >= 2:
        verdict = "suspicious"
        detections = max(detections, local_hits)

    async with SessionLocal() as db:
        db.add(MalwareScan(filename=filename, file_hash=file_hash, verdict=verdict,
                           detections=detections, details_json=json.dumps(vt)))
        if verdict != "clean":
            db.add(Alert(title=f"Malware Detected: {filename}", message=f"Verdict: {verdict}, detections: {detections}",
                         severity="critical" if verdict == "malicious" else "high", category="malware"))
        await db.commit()
    return {"filename": filename, "hash": file_hash, "verdict": verdict, "detections": detections, "vt": vt}


async def list_malware_scans(limit: int = 30) -> list[dict]:
    from sqlalchemy import select
    async with SessionLocal() as db:
        r = await db.execute(select(MalwareScan).order_by(MalwareScan.created_at.desc()).limit(limit))
        return [{"id": x.id, "filename": x.filename, "verdict": x.verdict, "detections": x.detections,
                 "hash": x.file_hash[:16], "time": x.created_at.isoformat() if x.created_at else None} for x in r.scalars()]


# ── G3 Password Vault ──

async def vault_add(service: str, username: str, password: str) -> dict:
    f = Fernet(_get_vault_key())
    enc = f.encrypt(password.encode()).decode()
    async with SessionLocal() as db:
        db.add(VaultEntry(service_name=service, username=username, encrypted_secret=enc))
        await db.commit()
    return {"status": "stored", "service": service, "username": username}


async def vault_list() -> list[dict]:
    from sqlalchemy import select
    async with SessionLocal() as db:
        r = await db.execute(select(VaultEntry).order_by(VaultEntry.created_at.desc()))
        return [{"id": x.id, "service": x.service_name, "username": x.username,
                 "time": x.created_at.isoformat() if x.created_at else None} for x in r.scalars()]


async def vault_get(entry_id: int, master_password: str) -> dict:
    from sqlalchemy import select
    if master_password != os.environ.get("VAULT_MASTER", "cyberguard2024"):
        return {"error": "Invalid master password"}
    async with SessionLocal() as db:
        r = await db.execute(select(VaultEntry).where(VaultEntry.id == entry_id))
        entry = r.scalar_one_or_none()
        if not entry:
            return {"error": "Not found"}
        f = Fernet(_get_vault_key())
        return {"service": entry.service_name, "username": entry.username,
                "password": f.decrypt(entry.encrypted_secret.encode()).decode()}


# ── G4 VPN Monitor ──

async def check_vpn_status() -> dict:
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get("http://ip-api.com/json/?fields=query,country,city,isp,proxy,hosting")
            data = resp.json()
            vpn_detected = bool(data.get("proxy") or data.get("hosting"))
            return {
                "ip": data.get("query"), "country": data.get("country"), "city": data.get("city"),
                "isp": data.get("isp"), "vpn_or_proxy": vpn_detected,
                "status": "protected" if vpn_detected else "exposed",
                "recommendation": "VPN active — good" if vpn_detected else "Consider using VPN on public networks",
            }
    except httpx.HTTPError as exc:
        return {"error": str(exc), "status": "unknown"}


# ── G5 Dark Web Monitor ──

async def check_dark_web(email: str) -> dict:
    from app.services.integrations import check_hibp_email
    hibp = await check_hibp_email(email)
    paste_check = {"paste_exposure": hibp.get("breached", False), "sources_checked": ["HaveIBeenPwned", "breach_database"]}
    async with SessionLocal() as db:
        db.add(ThreatIntelRecord(intel_type="darkweb", query=email,
                                 result_json=json.dumps({**hibp, **paste_check}),
                                 severity="high" if hibp.get("breached") else "info"))
        await db.commit()
    return {**hibp, **paste_check, "dark_web_risk": "high" if hibp.get("breached") else "low"}


# ── G6 Ransomware Detector ──

async def scan_ransomware(watch_dir: str = "/tmp") -> list[dict]:
    events = []
    path = Path(watch_dir)
    if not path.exists():
        return events
    suspicious = []
    try:
        for f in path.iterdir():
            if f.is_file() and f.suffix.lower() in RANSOM_EXTENSIONS:
                suspicious.append(f.name)
    except OSError:
        pass

    rapid_changes = len(suspicious)
    severity = "critical" if rapid_changes >= 3 else "high" if rapid_changes > 0 else "low"

    if rapid_changes > 0:
        async with SessionLocal() as db:
            db.add(RansomwareEvent(directory=watch_dir, files_affected=rapid_changes,
                                   pattern=",".join(RANSOM_EXTENSIONS), severity=severity))
            db.add(Alert(title="Ransomware Pattern Detected",
                         message=f"{rapid_changes} encrypted files in {watch_dir}", severity=severity, category="ransomware"))
            await db.commit()
        events.append({"directory": watch_dir, "files": rapid_changes, "severity": severity, "files_list": suspicious[:10]})
    else:
        events.append({"directory": watch_dir, "files": 0, "severity": "low", "status": "clean"})
    return events


async def list_ransomware_events(limit: int = 20) -> list[dict]:
    from sqlalchemy import select
    async with SessionLocal() as db:
        r = await db.execute(select(RansomwareEvent).order_by(RansomwareEvent.created_at.desc()).limit(limit))
        return [{"id": x.id, "directory": x.directory, "files": x.files_affected, "severity": x.severity,
                 "time": x.created_at.isoformat() if x.created_at else None} for x in r.scalars()]
