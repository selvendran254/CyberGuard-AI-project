"""Real system health monitoring via psutil — basic + Grafana-style detailed metrics."""

import platform
import time

import psutil

_prev_disk_io = None
_prev_net_io = None
_prev_io_ts: float | None = None


def _gb(n: float) -> float:
    return round(n / (1024**3), 2)


def _mb(n: float) -> float:
    return round(n / (1024**2), 2)


def _safe(fn, default=None):
    try:
        return fn()
    except (OSError, AttributeError, PermissionError, NotImplementedError):
        return default


def get_system_health() -> dict:
    cpu = psutil.cpu_percent(interval=0.5)
    mem = psutil.virtual_memory()
    disk = psutil.disk_usage("/")

    return {
        "cpu": {
            "percent": round(cpu, 1),
            "cores": psutil.cpu_count(logical=True) or 0,
            "load_avg": list(psutil.getloadavg()) if hasattr(psutil, "getloadavg") else [],
        },
        "ram": {
            "percent": round(mem.percent, 1),
            "used_gb": _gb(mem.used),
            "total_gb": _gb(mem.total),
        },
        "disk": {
            "percent": round(disk.percent, 1),
            "used_gb": _gb(disk.used),
            "total_gb": _gb(disk.total),
        },
        "uptime_hours": round((time.time() - psutil.boot_time()) / 3600, 1),
    }


def _io_rates() -> tuple[dict, dict]:
    global _prev_disk_io, _prev_net_io, _prev_io_ts

    disk_io = psutil.disk_io_counters()
    net_io = psutil.net_io_counters()
    now = time.time()

    disk_rate = {"read_mb_s": 0.0, "write_mb_s": 0.0}
    net_rate = {"sent_mb_s": 0.0, "recv_mb_s": 0.0, "packets_sent_s": 0.0, "packets_recv_s": 0.0}

    if _prev_disk_io and _prev_net_io and _prev_io_ts:
        dt = max(now - _prev_io_ts, 0.001)
        disk_rate = {
            "read_mb_s": round((disk_io.read_bytes - _prev_disk_io.read_bytes) / dt / (1024**2), 2),
            "write_mb_s": round((disk_io.write_bytes - _prev_disk_io.write_bytes) / dt / (1024**2), 2),
            "read_iops": round((disk_io.read_count - _prev_disk_io.read_count) / dt, 1),
            "write_iops": round((disk_io.write_count - _prev_disk_io.write_count) / dt, 1),
        }
        net_rate = {
            "sent_mb_s": round((net_io.bytes_sent - _prev_net_io.bytes_sent) / dt / (1024**2), 2),
            "recv_mb_s": round((net_io.bytes_recv - _prev_net_io.bytes_recv) / dt / (1024**2), 2),
            "packets_sent_s": round((net_io.packets_sent - _prev_net_io.packets_sent) / dt, 1),
            "packets_recv_s": round((net_io.packets_recv - _prev_net_io.packets_recv) / dt, 1),
        }

    _prev_disk_io = disk_io
    _prev_net_io = net_io
    _prev_io_ts = now

    disk_totals = {
        "read_gb": _gb(disk_io.read_bytes),
        "write_gb": _gb(disk_io.write_bytes),
        "read_count": disk_io.read_count,
        "write_count": disk_io.write_count,
    }
    net_totals = {
        "sent_gb": _gb(net_io.bytes_sent),
        "recv_gb": _gb(net_io.bytes_recv),
        "packets_sent": net_io.packets_sent,
        "packets_recv": net_io.packets_recv,
        "errors_in": net_io.errin,
        "errors_out": net_io.errout,
        "drops_in": net_io.dropin,
        "drops_out": net_io.dropout,
    }

    return {**disk_totals, **disk_rate}, {**net_totals, **net_rate}


def get_detailed_metrics() -> dict:
    """Full system snapshot for Grafana-style monitoring dashboard."""
    per_core = psutil.cpu_percent(interval=0.3, percpu=True)
    cpu_avg = round(sum(per_core) / len(per_core), 1) if per_core else 0.0

    mem = psutil.virtual_memory()
    swap = psutil.swap_memory()
    disk_root = psutil.disk_usage("/")
    disk_rate, net_rate = _io_rates()

    freq = _safe(lambda: psutil.cpu_freq())
    load = list(psutil.getloadavg()) if hasattr(psutil, "getloadavg") else []
    cpu_times = psutil.cpu_times_percent(interval=0.1)
    cpu_stats = _safe(lambda: psutil.cpu_stats())

    partitions = []
    for part in psutil.disk_partitions(all=False):
        try:
            usage = psutil.disk_usage(part.mountpoint)
            partitions.append({
                "device": part.device,
                "mountpoint": part.mountpoint,
                "fstype": part.fstype,
                "percent": round(usage.percent, 1),
                "used_gb": _gb(usage.used),
                "total_gb": _gb(usage.total),
                "free_gb": _gb(usage.free),
            })
        except (OSError, PermissionError):
            continue

    interfaces = []
    addrs = psutil.net_if_addrs()
    stats = psutil.net_if_stats()
    per_nic = psutil.net_io_counters(pernic=True)
    for name, io in per_nic.items():
        if name == "lo":
            continue
        nic_addrs = []
        for addr in addrs.get(name, []):
            if addr.family.name in ("AF_INET", "AF_INET6"):
                nic_addrs.append(addr.address)
        st = stats.get(name)
        interfaces.append({
            "name": name,
            "addresses": nic_addrs,
            "is_up": st.isup if st else False,
            "speed_mbps": st.speed if st and st.speed > 0 else None,
            "sent_mb": _mb(io.bytes_sent),
            "recv_mb": _mb(io.bytes_recv),
            "packets_sent": io.packets_sent,
            "packets_recv": io.packets_recv,
            "errors": io.errin + io.errout,
            "drops": io.dropin + io.dropout,
        })

    processes = []
    for proc in psutil.process_iter(["pid", "name", "username", "cpu_percent", "memory_percent", "status"]):
        try:
            info = proc.info
            processes.append({
                "pid": info["pid"],
                "name": info["name"] or "unknown",
                "user": info["username"] or "unknown",
                "cpu_percent": round(info["cpu_percent"] or 0, 1),
                "memory_percent": round(info["memory_percent"] or 0, 1),
                "status": (info["status"] or "unknown") if isinstance(info["status"], str) else str(info["status"] or "unknown"),
            })
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    processes.sort(key=lambda p: p["cpu_percent"], reverse=True)
    status_counts: dict[str, int] = {}
    for p in processes:
        st = p["status"].lower()
        status_counts[st] = status_counts.get(st, 0) + 1

    conn_status: dict[str, int] = {}
    listening_ports = 0
    for conn in (_safe(lambda: psutil.net_connections(), []) or []):
        st = str(conn.status) if conn.status else "NONE"
        conn_status[st] = conn_status.get(st, 0) + 1
        if st == "LISTEN" and conn.laddr:
            listening_ports += 1

    temps = []
    for name, entries in (_safe(lambda: psutil.sensors_temperatures(), {}) or {}).items():
        for entry in entries:
            if entry.current is not None:
                temps.append({
                    "label": f"{name} {entry.label or ''}".strip(),
                    "celsius": round(entry.current, 1),
                    "high": entry.high,
                    "critical": entry.critical,
                })

    battery = _safe(lambda: psutil.sensors_battery())
    boot = psutil.boot_time()
    uptime_sec = time.time() - boot

    users = [
        {"name": u.name, "terminal": u.terminal or "-", "host": u.host or "-", "started": u.started}
        for u in (_safe(lambda: psutil.users(), []) or [])
    ]

    return {
        "timestamp": time.time(),
        "host": {
            "hostname": platform.node(),
            "os": platform.system(),
            "os_release": platform.release(),
            "architecture": platform.machine(),
            "processor": platform.processor() or "unknown",
            "python_psutil": psutil.__version__,
            "boot_time": boot,
            "uptime_sec": round(uptime_sec),
            "uptime_human": _format_uptime(uptime_sec),
        },
        "cpu": {
            "percent": cpu_avg,
            "cores_logical": psutil.cpu_count(logical=True) or 0,
            "cores_physical": psutil.cpu_count(logical=False) or 0,
            "per_core": [round(c, 1) for c in per_core],
            "load_1m": round(load[0], 2) if len(load) > 0 else 0,
            "load_5m": round(load[1], 2) if len(load) > 1 else 0,
            "load_15m": round(load[2], 2) if len(load) > 2 else 0,
            "freq_mhz": round(freq.current, 0) if freq and freq.current else None,
            "freq_min_mhz": round(freq.min, 0) if freq and freq.min else None,
            "freq_max_mhz": round(freq.max, 0) if freq and freq.max else None,
            "times": {
                "user": round(cpu_times.user, 1),
                "system": round(cpu_times.system, 1),
                "idle": round(cpu_times.idle, 1),
                "iowait": round(getattr(cpu_times, "iowait", 0) or 0, 1),
                "nice": round(getattr(cpu_times, "nice", 0) or 0, 1),
                "irq": round(getattr(cpu_times, "irq", 0) or 0, 1),
                "softirq": round(getattr(cpu_times, "softirq", 0) or 0, 1),
                "steal": round(getattr(cpu_times, "steal", 0) or 0, 1),
            },
            "stats": {
                "ctx_switches": cpu_stats.ctx_switches if cpu_stats else None,
                "interrupts": cpu_stats.interrupts if cpu_stats else None,
                "soft_interrupts": getattr(cpu_stats, "soft_interrupts", None) if cpu_stats else None,
            } if cpu_stats else {},
        },
        "memory": {
            "percent": round(mem.percent, 1),
            "used_gb": _gb(mem.used),
            "available_gb": _gb(mem.available),
            "free_gb": _gb(mem.free),
            "total_gb": _gb(mem.total),
            "cached_gb": _gb(getattr(mem, "cached", 0) or 0),
            "buffers_gb": _gb(getattr(mem, "buffers", 0) or 0),
            "shared_gb": _gb(getattr(mem, "shared", 0) or 0),
            "active_gb": _gb(getattr(mem, "active", 0) or 0) if hasattr(mem, "active") else None,
            "inactive_gb": _gb(getattr(mem, "inactive", 0) or 0) if hasattr(mem, "inactive") else None,
            "swap_percent": round(swap.percent, 1),
            "swap_used_gb": _gb(swap.used),
            "swap_total_gb": _gb(swap.total),
            "swap_free_gb": _gb(swap.free),
        },
        "disk": {
            "root_percent": round(disk_root.percent, 1),
            "root_used_gb": _gb(disk_root.used),
            "root_total_gb": _gb(disk_root.total),
            "partitions": partitions,
            "io": disk_rate,
        },
        "network": {
            "io": net_rate,
            "interfaces": interfaces,
            "connection_count": sum(conn_status.values()),
            "connections_by_status": conn_status,
            "listening_ports": listening_ports,
        },
        "processes": {
            "total": len(psutil.pids()),
            "running": _count_running_processes(),
            "by_status": status_counts,
            "top_cpu": processes[:20],
            "top_memory": sorted(processes, key=lambda p: p["memory_percent"], reverse=True)[:20],
        },
        "sensors": {
            "temperatures": temps[:20],
            "battery": {
                "percent": round(battery.percent, 1) if battery else None,
                "plugged": battery.power_plugged if battery else None,
                "secs_left": battery.secsleft if battery and battery.secsleft != psutil.POWER_TIME_UNLIMITED else None,
            } if battery else None,
        },
        "users": users,
    }


def _count_running_processes() -> int:
    count = 0
    for proc in psutil.process_iter(["status"]):
        try:
            if proc.info.get("status") == psutil.STATUS_RUNNING:
                count += 1
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return count


def _format_uptime(seconds: float) -> str:
    d = int(seconds // 86400)
    h = int((seconds % 86400) // 3600)
    m = int((seconds % 3600) // 60)
    parts = []
    if d:
        parts.append(f"{d}d")
    if h or d:
        parts.append(f"{h}h")
    parts.append(f"{m}m")
    return " ".join(parts)
