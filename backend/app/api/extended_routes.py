"""Extended API routes — G1-G6, N1-N5, D2-D6."""

from fastapi import APIRouter, Depends, File, UploadFile
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.extended import BlockIPRequest, DarkWebRequest, VaultAddRequest, VaultUnlockRequest
from app.services.advanced_network import (
    block_ip, capture_packets, geolocate_ips, limit_bandwidth, list_bandwidth_rules,
    list_blocked_ips, list_geo_records, list_packets, list_wifi_scans, network_topology,
    scan_wifi, unblock_ip,
)
from app.services.advanced_security import (
    check_dark_web, check_vpn_status, list_integrity_checks, list_malware_scans,
    list_ransomware_events, scan_file_integrity, scan_file_malware, scan_ransomware,
    vault_add, vault_get, vault_list,
)
from app.services.reports_timeline import build_timeline, generate_pdf_report, send_daily_digest

router = APIRouter(prefix="/api/ext")


# ── G1-G6 Security ──
@router.post("/integrity/scan")
async def g1_scan_integrity():
    return await scan_file_integrity()


@router.get("/integrity")
async def g1_list_integrity():
    return await list_integrity_checks()


@router.post("/malware/scan")
async def g2_malware_scan(file: UploadFile = File(...)):
    content = await file.read()
    return await scan_file_malware(file.filename or "unknown", content)


@router.get("/malware")
async def g2_list_scans():
    return await list_malware_scans()


@router.post("/vault/add")
async def g3_vault_add(body: VaultAddRequest):
    return await vault_add(body.service, body.username, body.password)


@router.get("/vault")
async def g3_vault_list():
    return await vault_list()


@router.post("/vault/unlock")
async def g3_vault_unlock(body: VaultUnlockRequest):
    return await vault_get(body.entry_id, body.master_password)


@router.get("/vpn")
async def g4_vpn_status():
    return await check_vpn_status()


@router.post("/darkweb")
async def g5_darkweb(body: DarkWebRequest):
    return await check_dark_web(body.email)


@router.post("/ransomware/scan")
async def g6_ransomware_scan(watch_dir: str = "/tmp"):
    return await scan_ransomware(watch_dir)


@router.get("/ransomware")
async def g6_list_ransomware():
    return await list_ransomware_events()


# ── N1-N5 Network ──
@router.post("/packets/capture")
async def n1_capture():
    return await capture_packets()


@router.get("/packets")
async def n1_list_packets():
    return await list_packets()


@router.get("/geoip")
async def n2_geoip():
    return await geolocate_ips()


@router.get("/geoip/history")
async def n2_geo_history():
    return await list_geo_records()


@router.get("/bandwidth")
async def n3_bandwidth():
    return list_bandwidth_rules()


@router.post("/bandwidth/limit/{pid}")
async def n3_limit(pid: int):
    return await limit_bandwidth(pid)


@router.post("/wifi/scan")
async def n4_wifi_scan():
    return await scan_wifi()


@router.get("/wifi")
async def n4_wifi_list():
    return await list_wifi_scans()


@router.post("/block")
async def n5_block_ip(body: BlockIPRequest):
    return await block_ip(body.ip, body.reason)


@router.delete("/block/{ip}")
async def n5_unblock(ip: str):
    return await unblock_ip(ip)


@router.get("/blocked")
async def n5_list_blocked():
    return await list_blocked_ips()


@router.get("/topology")
async def d4_topology():
    return network_topology()


# ── D2-D5 Reports ──
@router.get("/report/pdf")
async def d2_pdf_report():
    pdf = generate_pdf_report()
    return Response(content=pdf, media_type="application/pdf",
                    headers={"Content-Disposition": "attachment; filename=cyberguard-report.pdf"})


@router.post("/report/email")
async def d3_email_digest():
    return await send_daily_digest()


@router.get("/timeline")
async def d5_timeline(limit: int = 100):
    return await build_timeline(limit)
