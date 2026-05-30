"""Option E — Network monitoring: connections, bandwidth, suspicious traffic."""

import json
import re
from datetime import datetime, timezone

import psutil

from app.database import SessionLocal
from app.models.tables import NetworkRecord

SUSPICIOUS_PORTS = {4444, 5555, 6666, 31337, 9001, 3333, 8443}
SUSPICIOUS_PROCESSES = {"xmrig", "nc", "ncat", "meterpreter", "minerd", "cryptonight"}
HIGH_BANDWIDTH_THRESHOLD = 10_000_000  # 10 MB per snapshot window

_prev_io: dict | None = None


def get_network_overview() -> dict:
    global _prev_io
    connections: list[dict] = []
    suspicious: list[dict] = []

    for conn in psutil.net_connections(kind="inet"):
        if not conn.laddr:
            continue
        proc_name = "unknown"
        if conn.pid:
            try:
                proc_name = psutil.Process(conn.pid).name()
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass

        local = f"{conn.laddr.ip}:{conn.laddr.port}"
        remote = f"{conn.raddr.ip}:{conn.raddr.port}" if conn.raddr else "*:*"
        entry = {
            "local": local,
            "remote": remote,
            "status": conn.status,
            "protocol": "tcp" if conn.type.name == "SOCK_STREAM" else "udp",
            "process": proc_name,
            "pid": conn.pid or 0,
        }
        connections.append(entry)

        is_susp = (
            (conn.laddr.port in SUSPICIOUS_PORTS)
            or (conn.raddr and conn.raddr.port in SUSPICIOUS_PORTS)
            or (proc_name.lower() in SUSPICIOUS_PROCESSES)
        )
        if is_susp:
            suspicious.append(entry)

    io = psutil.net_io_counters()
    bandwidth = {"bytes_sent": io.bytes_sent, "bytes_recv": io.bytes_recv,
                 "packets_sent": io.packets_sent, "packets_recv": io.packets_recv}

    delta = {"sent_per_sec": 0, "recv_per_sec": 0}
    if _prev_io:
        delta["sent_per_sec"] = max(0, io.bytes_sent - _prev_io["bytes_sent"])
        delta["recv_per_sec"] = max(0, io.bytes_recv - _prev_io["bytes_recv"])
    _prev_io = {"bytes_sent": io.bytes_sent, "bytes_recv": io.bytes_recv}

    per_proc: list[dict] = []
    for proc in psutil.process_iter(["pid", "name"]):
        try:
            io_counters = proc.io_counters()
            if io_counters.read_bytes + io_counters.write_bytes > 100000:
                per_proc.append({
                    "pid": proc.info["pid"],
                    "name": proc.info["name"],
                    "read_bytes": io_counters.read_bytes,
                    "write_bytes": io_counters.write_bytes,
                })
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    per_proc.sort(key=lambda x: x["write_bytes"], reverse=True)

    dns_queries = _read_dns_hints()

    return {
        "connection_count": len(connections),
        "suspicious_count": len(suspicious),
        "connections": connections[:50],
        "suspicious": suspicious[:20],
        "bandwidth": bandwidth,
        "bandwidth_delta": delta,
        "top_io_processes": per_proc[:15],
        "dns_queries": dns_queries,
        "high_outbound": delta["sent_per_sec"] > HIGH_BANDWIDTH_THRESHOLD,
    }


def _read_dns_hints() -> list[dict]:
    """Parse recent DNS-related log lines if available."""
    import os
    queries: list[dict] = []
    paths = ["/var/log/syslog", "/var/log/messages"]
    pattern = re.compile(r"(query|DNS|resolve)[:\s]+(\S+)", re.I)
    for path in paths:
        if not os.path.exists(path):
            continue
        try:
            with open(path, encoding="utf-8", errors="ignore") as f:
                for line in f.readlines()[-200:]:
                    m = pattern.search(line)
                    if m:
                        domain = m.group(2).strip("'\"")
                        suspicious = any(x in domain.lower() for x in ("malware", "c2", "botnet", "crypto"))
                        queries.append({"domain": domain, "suspicious": suspicious, "source": path})
        except OSError:
            continue
    return queries[-20:]


async def store_network_snapshot() -> int:
    overview = get_network_overview()
    susp_keys = {f"{c['local']}|{c['remote']}" for c in overview["suspicious"]}
    count = 0
    async with SessionLocal() as db:
        for conn in overview["connections"][:30]:
            key = f"{conn['local']}|{conn['remote']}"
            susp = 1 if key in susp_keys else 0
            db.add(NetworkRecord(
                local_addr=conn["local"], remote_addr=conn["remote"],
                status=conn["status"], protocol=conn["protocol"],
                process=conn["process"], pid=conn["pid"],
                bytes_sent=overview["bandwidth_delta"]["sent_per_sec"],
                bytes_recv=overview["bandwidth_delta"]["recv_per_sec"],
                suspicious=susp,
            ))
            count += 1
        await db.commit()
    return count
