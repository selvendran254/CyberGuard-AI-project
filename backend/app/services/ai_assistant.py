"""AI Security Assistant — Ollama (Llama 3) with rule-based fallback."""

import json

import httpx

from app.config import settings
from app.services.security_monitor import get_security_overview
from app.services.system_monitor import get_system_health
from app.services.threat_engine import calculate_threat_score


SYSTEM_PROMPT = """You are CyberGuard AI, an expert cybersecurity analyst assistant.
Analyze system/security context and give concise, actionable recommendations.
Focus on: failed logins, open ports, firewall, resource usage, USB threats.
Be direct. Use bullet points. Do not invent data not present in context."""


def _build_context() -> str:
    health = get_system_health()
    security = get_security_overview()
    threat = calculate_threat_score()
    return json.dumps({
        "system_health": health,
        "security_overview": {
            "failed_logins": security["failed_login_count"],
            "open_ports": security["open_port_count"],
            "firewall_active": security["firewall"].get("active"),
            "suspicious_ports": security["suspicious_ports"],
        },
        "threat_score": threat,
    }, indent=2)


async def _ollama_chat(prompt: str, context: str) -> str | None:
    if not (settings.ollama_base_url or "").strip():
        return None
    payload = {
        "model": settings.ollama_model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Context:\n{context}\n\nQuestion:\n{prompt}"},
        ],
        "stream": False,
    }
    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(f"{settings.ollama_base_url}/api/chat", json=payload)
            if resp.status_code == 200:
                return resp.json().get("message", {}).get("content")
    except httpx.HTTPError:
        return None
    return None


def _fallback_response(question: str, context: str) -> str:
    ctx = json.loads(context)
    threat = ctx.get("threat_score", {})
    security = ctx.get("security_overview", {})
    health = ctx.get("system_health", {})

    lines = [
        "**CyberGuard AI (Offline Mode)** — Ollama not available. Rule-based analysis:",
        f"- Current risk score: **{threat.get('risk_score', 0)}/100** ({threat.get('risk_level', 'unknown')})",
    ]

    q = question.lower()
    if "login" in q or "ssh" in q or "brute" in q:
        lines.append(f"- Failed login attempts (24h): **{security.get('failed_logins', 0)}**")
        lines.append("- Recommendation: disable password auth, use SSH keys, enable fail2ban.")
    if "port" in q or "network" in q:
        lines.append(f"- Open listening ports: **{security.get('open_ports', 0)}**")
        if security.get("suspicious_ports"):
            lines.append("- Suspicious ports detected — review and close unnecessary services.")
    if "firewall" in q:
        active = security.get("firewall_active")
        lines.append(f"- Firewall active: **{active}**")
        if not active:
            lines.append("- Recommendation: enable UFW/nftables immediately.")
    if "cpu" in q or "ram" in q or "disk" in q or "performance" in q:
        lines.append(f"- CPU: {health.get('cpu', {}).get('percent')}% | RAM: {health.get('ram', {}).get('percent')}% | Disk: {health.get('disk', {}).get('percent')}%")

    if len(lines) <= 2:
        for factor in threat.get("factors", []):
            lines.append(f"- ⚠ {factor['factor']}: {factor.get('detail', '')}")
        lines.append("- Run `sudo ufw enable`, patch system packages, and review open ports.")

    return "\n".join(lines)


async def chat(question: str) -> dict:
    context = _build_context()
    answer = await _ollama_chat(question, context)
    mode = "ollama"
    if not answer:
        answer = _fallback_response(question, context)
        mode = "fallback"
    return {"answer": answer, "mode": mode, "context_used": context}


async def analyze_logs() -> dict:
    context = _build_context()
    prompt = (
        "Analyze the current system and security context. "
        "List top 5 risks and give prioritized remediation steps."
    )
    result = await chat(prompt)
    result["analysis_type"] = "automated_log_review"
    return result
