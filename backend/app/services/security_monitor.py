"""Security monitoring: logins, ports, processes, firewall."""

import json
import re
import subprocess
from datetime import datetime, timedelta, timezone

import psutil


def _run(cmd: list[str]) -> str:
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=8)
        return result.stdout.strip()
    except (subprocess.SubprocessError, FileNotFoundError):
        return ""


def get_failed_login_attempts(limit: int = 20) -> list[dict]:
    attempts: list[dict] = []
    since = (datetime.now(timezone.utc) - timedelta(hours=24)).strftime("%Y-%m-%d %H:%M:%S")

    journal = _run([
        "journalctl", "_SYSTEMD_UNIT=ssh.service", "--since", since,
        "--no-pager", "-n", "200",
    ])
    auth_log_paths = ["/var/log/auth.log", "/var/log/secure"]
    lines = journal.splitlines() if journal else []

    if not lines:
        for path in auth_log_paths:
            try:
                with open(path, encoding="utf-8", errors="ignore") as f:
                    lines.extend(f.readlines()[-300:])
            except OSError:
                continue

    patterns = [
        r"Failed password for (?:invalid user )?(?P<user>\S+) from (?P<ip>\S+)",
        r"authentication failure.*rhost=(?P<ip>\S+).*user=(?P<user>\S+)",
        r"Invalid user (?P<user>\S+) from (?P<ip>\S+)",
    ]

    for line in reversed(lines):
        for pattern in patterns:
            match = re.search(pattern, line)
            if match:
                attempts.append({
                    "user": match.groupdict().get("user", "unknown"),
                    "ip": match.groupdict().get("ip", "unknown"),
                    "raw": line[-200:],
                })
                break
        if len(attempts) >= limit:
            break

    return attempts


def get_open_ports(limit: int = 30) -> list[dict]:
    ports: list[dict] = []
    for conn in psutil.net_connections(kind="inet"):
        if conn.status != psutil.CONN_LISTEN or not conn.laddr:
            continue
        proc_name = "unknown"
        if conn.pid:
            try:
                proc_name = psutil.Process(conn.pid).name()
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
        ports.append({
            "port": conn.laddr.port,
            "address": conn.laddr.ip,
            "protocol": "tcp" if conn.type.name == "SOCK_STREAM" else "udp",
            "process": proc_name,
            "pid": conn.pid,
        })

    ports.sort(key=lambda p: p["port"])
    return ports[:limit]


def get_running_processes(limit: int = 25) -> list[dict]:
    processes: list[dict] = []
    for proc in psutil.process_iter(["pid", "name", "username", "cpu_percent", "memory_percent"]):
        try:
            info = proc.info
            processes.append({
                "pid": info["pid"],
                "name": info["name"] or "unknown",
                "user": info["username"] or "unknown",
                "cpu_percent": round(info["cpu_percent"] or 0, 1),
                "memory_percent": round(info["memory_percent"] or 0, 1),
            })
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    processes.sort(key=lambda p: p["cpu_percent"], reverse=True)
    return processes[:limit]


def get_firewall_status() -> dict:
    ufw = _run(["ufw", "status"])
    if ufw and "Status:" in ufw:
        active = "active" in ufw.lower()
        return {"type": "ufw", "active": active, "status": ufw.splitlines()[0], "raw": ufw[:500]}

    nft = _run(["nft", "list", "ruleset"])
    if nft and len(nft) > 20:
        return {"type": "nftables", "active": True, "status": "rules present", "raw": nft[:500]}

    ipt = _run(["iptables", "-L", "-n"])
    if ipt:
        # Has rules output — treat as active if DROP/REJECT policies or rules exist
        active = "DROP" in ipt or "REJECT" in ipt or ipt.count("\n") > 3
        return {"type": "iptables", "active": active, "status": "rules present" if active else "permissive/default", "raw": ipt[:500]}

    return {"type": "unknown", "active": None, "status": "cannot detect (may need sudo)", "raw": ""}


def get_security_overview() -> dict:
    failed = get_failed_login_attempts()
    ports = get_open_ports()
    firewall = get_firewall_status()

    suspicious_ports = [p for p in ports if p["port"] in {23, 4444, 5555, 6666, 31337}]
    unique_ips = {a["ip"] for a in failed}

    return {
        "failed_login_count": len(failed),
        "unique_attacker_ips": len(unique_ips),
        "open_port_count": len(ports),
        "suspicious_port_count": len(suspicious_ports),
        "firewall": firewall,
        "recent_failed_logins": failed[:10],
        "suspicious_ports": suspicious_ports,
        "top_processes": get_running_processes(10),
    }


def security_events_from_overview(overview: dict) -> list[dict]:
    events: list[dict] = []
    if overview["failed_login_count"] > 0:
        events.append({
            "event_type": "failed_login",
            "severity": "high" if overview["failed_login_count"] > 5 else "medium",
            "source": "auth.log/journalctl",
            "message": f"{overview['failed_login_count']} failed SSH login attempts in last 24h",
            "metadata_json": json.dumps({"ips": list({a['ip'] for a in overview['recent_failed_logins']})[:10]}),
        })
    if overview["firewall"].get("active") is False:
        events.append({
            "event_type": "firewall",
            "severity": "high",
            "source": "firewall",
            "message": "Firewall appears inactive or permissive",
            "metadata_json": "{}",
        })
    for port in overview["suspicious_ports"]:
        events.append({
            "event_type": "suspicious_port",
            "severity": "high",
            "source": "network",
            "message": f"Suspicious port {port['port']} open ({port['process']})",
            "metadata_json": json.dumps(port),
        })
    return events
