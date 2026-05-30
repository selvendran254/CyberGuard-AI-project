"""Option D — Threat intelligence: AbuseIPDB, CVE, HIBP, VirusTotal."""

import json

import httpx

from app.config import settings
from app.database import SessionLocal
from app.models.tables import ThreatIntelRecord


async def _store_intel(intel_type: str, query: str, result: dict, severity: str = "info") -> None:
    async with SessionLocal() as db:
        db.add(ThreatIntelRecord(
            intel_type=intel_type, query=query,
            result_json=json.dumps(result), severity=severity,
        ))
        await db.commit()


async def check_abuseipdb(ip: str) -> dict:
    if not settings.abuseipdb_api_key:
        return {"configured": False, "message": "Set ABUSEIPDB_API_KEY in .env"}

    url = "https://api.abuseipdb.com/api/v2/check"
    headers = {"Key": settings.abuseipdb_api_key, "Accept": "application/json"}
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(url, headers=headers, params={"ipAddress": ip, "maxAgeInDays": 90})
            data = resp.json()
            if resp.status_code == 200:
                abuse = data.get("data", {})
                score = abuse.get("abuseConfidenceScore", 0)
                result = {
                    "configured": True, "ip": ip,
                    "abuse_score": score,
                    "country": abuse.get("countryCode"),
                    "isp": abuse.get("isp"),
                    "total_reports": abuse.get("totalReports", 0),
                    "malicious": score >= 50,
                }
                sev = "high" if score >= 75 else "medium" if score >= 25 else "info"
                await _store_intel("abuseipdb", ip, result, sev)
                return result
            return {"configured": True, "error": data}
    except httpx.HTTPError as exc:
        return {"configured": True, "error": str(exc)}


async def check_cve(query: str) -> dict:
    """Search CVE via OSV/NVD-style lookup."""
    url = "https://cve.circl.lu/api/cve/" + query.upper()
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(url)
            if resp.status_code == 200:
                data = resp.json()
                result = {
                    "configured": True, "cve": query,
                    "summary": (data.get("summary") or "")[:500],
                    "cvss": data.get("cvss"),
                    "published": data.get("Published"),
                    "severity": "high" if (data.get("cvss") or 0) >= 7 else "medium",
                }
                await _store_intel("cve", query, result, result["severity"])
                return result
            return {"configured": True, "error": f"CVE {query} not found"}
    except httpx.HTTPError as exc:
        return {"configured": True, "error": str(exc)}


async def check_hibp_email(email: str) -> dict:
    if not settings.hibp_api_key:
        return {"configured": False, "message": "Set HIBP_API_KEY in .env"}

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(
                f"https://haveibeenpwned.com/api/v3/breachedaccount/{email}",
                headers={"hibp-api-key": settings.hibp_api_key, "User-Agent": "CyberGuard-AI"},
            )
            if resp.status_code == 404:
                result = {"configured": True, "email": email, "breached": False, "breaches": []}
                await _store_intel("hibp", email, result)
                return result
            if resp.status_code == 200:
                breaches = resp.json()
                result = {
                    "configured": True, "email": email, "breached": True,
                    "breach_count": len(breaches),
                    "breaches": [{"name": b["Name"], "date": b["BreachDate"]} for b in breaches[:10]],
                }
                await _store_intel("hibp", email, result, "high")
                return result
            return {"configured": True, "error": resp.text[:200]}
    except httpx.HTTPError as exc:
        return {"configured": True, "error": str(exc)}


async def virustotal_check_hash(file_hash: str) -> dict:
    if not settings.virustotal_api_key:
        return {"configured": False, "message": "Set VIRUSTOTAL_API_KEY in .env"}
    url = f"https://www.virustotal.com/api/v3/files/{file_hash}"
    headers = {"x-apikey": settings.virustotal_api_key}
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(url, headers=headers)
            if resp.status_code == 200:
                stats = resp.json().get("data", {}).get("attributes", {}).get("last_analysis_stats", {})
                malicious = stats.get("malicious", 0)
                result = {"configured": True, "hash": file_hash, "stats": stats, "malicious": malicious > 0}
                sev = "critical" if malicious > 5 else "high" if malicious > 0 else "info"
                await _store_intel("virustotal", file_hash, result, sev)
                return result
            return {"configured": True, "error": resp.text[:200]}
    except httpx.HTTPError as exc:
        return {"configured": True, "error": str(exc)}


async def wazuh_status() -> dict:
    if not settings.wazuh_api_url:
        return {"configured": False, "message": "Set WAZUH_API_URL in .env"}
    try:
        async with httpx.AsyncClient(timeout=10.0, verify=False) as client:
            resp = await client.get(
                f"{settings.wazuh_api_url}/agents",
                auth=(settings.wazuh_api_user, settings.wazuh_api_password),
            )
            return {"configured": True, "status_code": resp.status_code, "preview": resp.text[:300]}
    except httpx.HTTPError as exc:
        return {"configured": True, "error": str(exc)}


def security_onion_status() -> dict:
    if not settings.security_onion_url:
        return {"configured": False, "message": "Set SECURITY_ONION_URL in .env"}
    return {"configured": True, "url": settings.security_onion_url, "status": "ready_to_connect"}
