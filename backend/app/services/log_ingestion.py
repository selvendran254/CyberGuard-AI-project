"""Option B — Live log ingestion from system log files."""

import asyncio
import os
import subprocess
from pathlib import Path

from app.database import SessionLocal
from app.models.tables import LogEntry

_file_offsets: dict[str, int] = {}
_seen_hashes: set[str] = set()
_MAX_SEEN = 5000


def _auth_level(line: str) -> str:
    if "Failed password" in line or "Invalid user" in line:
        return "CRITICAL"
    if "authentication failure" in line:
        return "ERROR"
    if "Accepted" in line:
        return "INFO"
    return "WARNING"


def _syslog_level(line: str) -> str:
    if any(x in line.lower() for x in ("error", "fail", "denied", "blocked")):
        return "ERROR"
    if "warn" in line.lower():
        return "WARNING"
    return "INFO"


LOG_SOURCES = [
    {"name": "auth.log", "path": "/var/log/auth.log", "level_map": _auth_level},
    {"name": "syslog", "path": "/var/log/syslog", "level_map": _syslog_level},
    {"name": "kern.log", "path": "/var/log/kern.log", "level_map": _syslog_level},
]


def _read_new_lines(path: str) -> list[str]:
    if not os.path.exists(path):
        return []
    try:
        size = os.path.getsize(path)
        offset = _file_offsets.get(path, max(0, size - 8192))
        with open(path, encoding="utf-8", errors="ignore") as f:
            f.seek(offset)
            lines = f.readlines()
            _file_offsets[path] = f.tell()
        return [ln.strip() for ln in lines if ln.strip()]
    except OSError:
        return []


def _read_journal(since_minutes: int = 5) -> list[str]:
    try:
        result = subprocess.run(
            ["journalctl", "--since", f"{since_minutes} min ago", "--no-pager", "-n", "100", "-p", "warning"],
            capture_output=True, text=True, timeout=10,
        )
        return [ln.strip() for ln in result.stdout.splitlines() if ln.strip() and not ln.startswith("--")]
    except (subprocess.SubprocessError, FileNotFoundError):
        return []


def _parse_line(source: str, line: str, level_fn) -> dict | None:
    h = f"{source}:{hash(line) % 10**12}"
    if h in _seen_hashes:
        return None
    _seen_hashes.add(h)
    if len(_seen_hashes) > _MAX_SEEN:
        _seen_hashes.clear()

    level = level_fn(line) if callable(level_fn) else "INFO"
    return {"source": source, "level": level, "message": line[-500:][:300], "raw_line": line[:1000]}


async def ingest_logs() -> int:
    entries: list[dict] = []

    for src in LOG_SOURCES:
        for line in _read_new_lines(src["path"]):
            parsed = _parse_line(src["name"], line, src["level_map"])
            if parsed:
                entries.append(parsed)

    for line in _read_journal():
        parsed = _parse_line("journalctl", line, _syslog_level)
        if parsed:
            entries.append(parsed)

    demo_log = Path(__file__).resolve().parents[3] / "data" / "sample_logs.txt"
    if demo_log.exists():
        for line in demo_log.read_text(encoding="utf-8").splitlines()[-20:]:
            parsed = _parse_line("sample", line, _auth_level)
            if parsed:
                entries.append(parsed)

    if not entries:
        return 0

    async with SessionLocal() as db:
        for e in entries:
            db.add(LogEntry(**e))
        await db.commit()
    return len(entries)


async def log_ingestion_loop(interval: float = 15.0) -> None:
    while True:
        try:
            await ingest_logs()
        except Exception:
            pass
        await asyncio.sleep(interval)
