"""Alert delivery — database + optional Telegram/email."""

import json

import httpx

from app.config import settings


async def send_telegram(title: str, message: str, severity: str) -> bool:
    if not settings.telegram_bot_token or not settings.telegram_chat_id:
        return False
    text = f"🚨 *CyberGuard AI* [{severity.upper()}]\n*{title}*\n{message}"
    url = f"https://api.telegram.org/bot{settings.telegram_bot_token}/sendMessage"
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(url, json={
                "chat_id": settings.telegram_chat_id,
                "text": text,
                "parse_mode": "Markdown",
            })
            return resp.status_code == 200
    except httpx.HTTPError:
        return False


async def send_email(title: str, message: str, severity: str) -> bool:
    if not settings.smtp_host or not settings.alert_email_to:
        return False
    try:
        import aiosmtplib
        from email.message import EmailMessage

        msg = EmailMessage()
        msg["Subject"] = f"[CyberGuard {severity.upper()}] {title}"
        msg["From"] = settings.smtp_user or "cyberguard@localhost"
        msg["To"] = settings.alert_email_to
        msg.set_content(message)

        await aiosmtplib.send(
            msg,
            hostname=settings.smtp_host,
            port=settings.smtp_port,
            username=settings.smtp_user or None,
            password=settings.smtp_password or None,
            start_tls=True,
        )
        return True
    except Exception:
        return False


async def dispatch_alert(title: str, message: str, severity: str, category: str) -> dict:
    telegram_sent = await send_telegram(title, message, severity)
    email_sent = await send_email(title, message, severity)
    return {
        "telegram_sent": telegram_sent,
        "email_sent": email_sent,
        "configured": {
            "telegram": bool(settings.telegram_bot_token),
            "email": bool(settings.smtp_host),
        },
    }
