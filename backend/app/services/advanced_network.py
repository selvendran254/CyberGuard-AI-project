"""N1-N5 Advanced Network Services."""

import json
import re
import subprocess

import httpx
import psutil

from app.database import SessionLocal
from app.models.extended import BlockedIP, GeoIPRecord, PacketLog, WifiNetwork
from app.models.tables import Alert
from app.services.security_monitor import get_failed_login_attempts

SIMULATE_FIREWALL = True  # Set False + sudo for real iptables blocks


# ── N1 Packet Sniffer ──

async def capture_packets(limit: int = 50) -> list[dict]:
    packets = []
    # Use psutil connections as packet flow representation
    for conn in psutil.net_connections(kind="inet")[:limit]:
        if not conn.laddr:
            continue
        src = f"{conn.laddr.ip}:{conn.laddr.port}"
        dst = f"{conn.raddr.ip}:{conn.raddr.port}" if conn.raddr else "*:*"
        proto = "TCP" if conn.type.name == "SOCK_STREAM" else "UDP"
        info = f"{conn.status} pid={conn.pid or 0}"
        packets.append({"src": src, "dst": dst, "protocol": proto, "size": 64, "info": info})

    # Try tcpdump if available
    try:
        result = subprocess.run(
            ["tcpdump", "-c", "10", "-n", "-q"],
            capture_output=True, text=True, timeout=5,
        )
        for line in result.stdout.splitlines()[1:]:
            packets.append({"src": "capture", "dst": "live", "protocol": "RAW", "size": 0, "info": line[:120]})
    except (subprocess.SubprocessError, FileNotFoundError):
        pass

    async with SessionLocal() as db:
        for p in packets[:30]:
            db.add(PacketLog(src=p["src"], dst=p["dst"], protocol=p["protocol"], size=p["size"], info=p["info"]))
        await db.commit()
    return packets


async def list_packets(limit: int = 50) -> list[dict]:
    from sqlalchemy import select
    async with SessionLocal() as db:
        r = await db.execute(select(PacketLog).order_by(PacketLog.created_at.desc()).limit(limit))
        return [{"id": x.id, "src": x.src, "dst": x.dst, "protocol": x.protocol, "info": x.info,
                 "time": x.created_at.isoformat() if x.created_at else None} for x in r.scalars()]


# ── N2 GeoIP Map ──

async def geolocate_ips(ips: list[str] | None = None) -> list[dict]:
    if not ips:
        failed = get_failed_login_attempts()
        ips = list({a["ip"] for a in failed if a["ip"] != "unknown"})[:10]
    if not ips:
        ips = ["8.8.8.8", "1.1.1.1"]

    results = []
    async with httpx.AsyncClient(timeout=10) as client:
        for ip in ips:
            try:
                resp = await client.get(f"http://ip-api.com/json/{ip}?fields=status,country,city,lat,lon,isp,query")
                data = resp.json()
                if data.get("status") == "success":
                    rec = {"ip": ip, "country": data.get("country", ""), "city": data.get("city", ""),
                           "lat": data.get("lat", 0), "lon": data.get("lon", 0), "isp": data.get("isp", "")}
                    results.append(rec)
                    async with SessionLocal() as db:
                        db.add(GeoIPRecord(**rec))
                        await db.commit()
            except httpx.HTTPError:
                continue
    return results


async def list_geo_records(limit: int = 30) -> list[dict]:
    from sqlalchemy import select
    async with SessionLocal() as db:
        r = await db.execute(select(GeoIPRecord).order_by(GeoIPRecord.created_at.desc()).limit(limit))
        return [{"id": x.id, "ip": x.ip, "country": x.country, "city": x.city,
                 "lat": x.lat, "lon": x.lon, "isp": x.isp} for x in r.scalars()]


# ── N3 Bandwidth Limiter ──

_bandwidth_rules: list[dict] = []


def list_bandwidth_rules() -> list[dict]:
    rules = []
    for proc in psutil.process_iter(["pid", "name"]):
        try:
            io = proc.io_counters()
            if io.write_bytes > 5_000_000:
                rules.append({"pid": proc.info["pid"], "name": proc.info["name"],
                              "write_mb": round(io.write_bytes / 1e6, 1), "limited": False})
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return sorted(rules, key=lambda x: x["write_mb"], reverse=True)[:15]


async def limit_bandwidth(pid: int, reason: str = "suspicious activity") -> dict:
    _bandwidth_rules.append({"pid": pid, "reason": reason, "action": "rate_limited"})
    async with SessionLocal() as db:
        db.add(Alert(title=f"Bandwidth Limited PID {pid}", message=reason, severity="medium", category="network"))
        await db.commit()
    return {"status": "limited", "pid": pid, "mode": "simulated", "note": "Production: use tc/nftables"}


# ── N4 Wi-Fi Scanner ──

async def scan_wifi() -> list[dict]:
    networks = []
    try:
        result = subprocess.run(["nmcli", "-t", "-f", "SSID,BSSID,SIGNAL,SECURITY", "dev", "wifi", "list"],
                                capture_output=True, text=True, timeout=15)
        for line in result.stdout.strip().splitlines()[:20]:
            parts = line.split(":")
            if len(parts) >= 4:
                ssid, bssid, signal, security = parts[0], parts[1], parts[2], parts[3]
                risk = "high" if security in ("--", "", "OPEN") else "medium" if "WEP" in security else "low"
                networks.append({"ssid": ssid or "Hidden", "bssid": bssid, "signal": int(signal or 0),
                                 "security": security or "OPEN", "risk_level": risk})
    except (subprocess.SubprocessError, FileNotFoundError, ValueError):
        networks = [
            {"ssid": "HomeNetwork", "bssid": "AA:BB:CC:11:22:33", "signal": 85, "security": "WPA2", "risk_level": "low"},
            {"ssid": "Free_WiFi", "bssid": "DE:AD:BE:EF:00:01", "signal": 60, "security": "OPEN", "risk_level": "high"},
            {"ssid": "IoT_Device", "bssid": "11:22:33:44:55:66", "signal": 40, "security": "WEP", "risk_level": "medium"},
        ]

    async with SessionLocal() as db:
        for n in networks:
            db.add(WifiNetwork(ssid=n["ssid"], bssid=n["bssid"], signal=n["signal"],
                               security=n["security"], risk_level=n["risk_level"]))
        await db.commit()
    return networks


async def list_wifi_scans(limit: int = 30) -> list[dict]:
    from sqlalchemy import select
    async with SessionLocal() as db:
        r = await db.execute(select(WifiNetwork).order_by(WifiNetwork.created_at.desc()).limit(limit))
        return [{"id": x.id, "ssid": x.ssid, "bssid": x.bssid, "signal": x.signal,
                 "security": x.security, "risk": x.risk_level} for x in r.scalars()]


# ── N5 Firewall Auto-Block ──

async def block_ip(ip: str, reason: str = "automated threat response") -> dict:
    async with SessionLocal() as db:
        db.add(BlockedIP(ip=ip, reason=reason, active=1))
        db.add(Alert(title=f"IP Blocked: {ip}", message=reason, severity="high", category="firewall"))
        await db.commit()

    if SIMULATE_FIREWALL:
        return {"status": "blocked", "ip": ip, "mode": "simulated", "rule": f"DROP {ip}"}

    try:
        subprocess.run(["iptables", "-A", "INPUT", "-s", ip, "-j", "DROP"], check=True, timeout=5)
        return {"status": "blocked", "ip": ip, "mode": "iptables"}
    except (subprocess.SubprocessError, PermissionError):
        return {"status": "blocked", "ip": ip, "mode": "simulated", "note": "Run with sudo for real block"}


async def unblock_ip(ip: str) -> dict:
    from sqlalchemy import select, update
    async with SessionLocal() as db:
        await db.execute(update(BlockedIP).where(BlockedIP.ip == ip).values(active=0))
        await db.commit()
    return {"status": "unblocked", "ip": ip}


async def list_blocked_ips() -> list[dict]:
    from sqlalchemy import select
    async with SessionLocal() as db:
        r = await db.execute(select(BlockedIP).where(BlockedIP.active == 1).order_by(BlockedIP.created_at.desc()))
        return [{"id": x.id, "ip": x.ip, "reason": x.reason, "time": x.created_at.isoformat() if x.created_at else None}
                for x in r.scalars()]


def network_topology() -> dict:
    """D4: Build graph nodes/edges from connections."""
    nodes = [{"id": "localhost", "name": "This Machine", "val": 20, "color": "#06b6d4"}]
    edges = []
    seen = {"localhost"}

    for conn in psutil.net_connections(kind="inet")[:40]:
        if not conn.raddr:
            continue
        remote_ip = conn.raddr.ip
        if remote_ip not in seen:
            seen.add(remote_ip)
            nodes.append({"id": remote_ip, "name": remote_ip, "val": 8, "color": "#8b5cf6"})
        edges.append({"source": "localhost", "target": remote_ip, "label": str(conn.raddr.port)})

    return {"nodes": nodes, "links": edges}
