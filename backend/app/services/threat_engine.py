"""Threat detection engine — aggregates signals into risk score."""

import json
from datetime import datetime, timezone

from app.services.network_monitor import get_network_overview
from app.services.security_monitor import get_security_overview
from app.services.system_monitor import get_system_health


def calculate_threat_score(
    usb_high_risk_count: int = 0,
    hardware_critical_count: int = 0,
) -> dict:
    health = get_system_health()
    security = get_security_overview()
    network = get_network_overview()

    factors: list[dict] = []
    score = 0

    if health["cpu"]["percent"] > 90:
        score += 10
        factors.append({"factor": "High CPU usage", "points": 10, "detail": f"{health['cpu']['percent']}%"})
    if health["ram"]["percent"] > 90:
        score += 10
        factors.append({"factor": "High RAM usage", "points": 10, "detail": f"{health['ram']['percent']}%"})
    if health["disk"]["percent"] > 95:
        score += 15
        factors.append({"factor": "Disk nearly full", "points": 15, "detail": f"{health['disk']['percent']}%"})

    failed = security["failed_login_count"]
    if failed > 0:
        pts = min(30, failed * 3)
        score += pts
        factors.append({"factor": "Failed login attempts", "points": pts, "detail": f"{failed} attempts"})

    if security["suspicious_port_count"] > 0:
        pts = security["suspicious_port_count"] * 15
        score += pts
        factors.append({"factor": "Suspicious open ports", "points": pts, "detail": str(security["suspicious_port_count"])})

    if security["firewall"].get("active") is False:
        score += 20
        factors.append({"factor": "Firewall inactive", "points": 20, "detail": security["firewall"].get("type", "unknown")})

    if usb_high_risk_count > 0:
        pts = min(25, usb_high_risk_count * 12)
        score += pts
        factors.append({"factor": "Unknown USB devices", "points": pts, "detail": str(usb_high_risk_count)})

    susp_net = network["suspicious_count"]
    if susp_net > 0:
        pts = min(20, susp_net * 5)
        score += pts
        factors.append({"factor": "Suspicious network connections", "points": pts, "detail": str(susp_net)})

    if network.get("high_outbound"):
        score += 15
        factors.append({"factor": "High outbound bandwidth", "points": 15, "detail": "Possible exfiltration"})

    suspicious_dns = sum(1 for q in network.get("dns_queries", []) if q.get("suspicious"))
    if suspicious_dns > 0:
        score += 10
        factors.append({"factor": "Suspicious DNS queries", "points": 10, "detail": str(suspicious_dns)})

    if hardware_critical_count > 0:
        pts = min(25, hardware_critical_count * 15)
        score += pts
        factors.append({"factor": "Hardware security events", "points": pts, "detail": str(hardware_critical_count)})

    score = min(100, score)

    if score >= 70:
        level = "critical"
    elif score >= 45:
        level = "high"
    elif score >= 20:
        level = "medium"
    else:
        level = "low"

    return {
        "risk_score": score,
        "risk_level": level,
        "factors": factors,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "factors_json": json.dumps(factors),
    }
