"""Transactional welcome and owner notification email delivery."""

from __future__ import annotations

import asyncio
import html
import logging
import random
import re
import smtplib
from datetime import datetime, timezone
from email.message import EmailMessage
from typing import Any
from zoneinfo import ZoneInfo

import httpx

from app.config import settings


logger = logging.getLogger(__name__)

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

INSIGHTS = [
    (
        "My RAG work is built around citation-first retrieval: every answer "
        "should carry a traceable source, not just a confident tone."
    ),
    (
        "The guardrail experiments focus on failure modes—because reliable "
        "agent behavior starts with understanding where a system breaks."
    ),
    (
        "A useful AI system is an engineering loop: retrieve, verify, refuse "
        "when evidence is weak, and keep the user in control."
    ),
    (
        "Behind the storefront is a practical systems habit: make the evidence "
        "visible, keep the architecture understandable, and ship the boring "
        "reliability work."
    ),
]


def _role_framing(visitor_role: str) -> str:
    role = visitor_role.casefold()
    if "recruit" in role:
        return "I built this storefront so the proof trail is easy to inspect."
    if "manager" in role:
        return "I built this storefront to make engineering depth and delivery tradeoffs visible."
    if "founder" in role:
        return "I built this storefront for fast, evidence-led conversations about product and systems."
    if "builder" in role:
        return "I built this storefront as a working notebook for fellow builders."
    return "I built this storefront to make the engineering story easy to explore."


def build_welcome_email(visitor: dict[str, Any]) -> tuple[str, str]:
    """Return HTML and plain-text welcome email bodies."""
    name = html.escape(visitor["name"])
    organization = html.escape(visitor["organization"])
    role = html.escape(visitor["visitor_role"])
    insight = random.choice(INSIGHTS)
    framing = _role_framing(visitor["visitor_role"])
    linkedin_url = settings.linkedin_url
    portfolio_url = settings.portfolio_url
    github_url = "https://github.com/Mainak156"

    html_body = f"""<!doctype html>
<html><body style="margin:0;background:#07111f;color:#dbeafe;font-family:Arial,sans-serif">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#07111f;padding:32px 12px">
<tr><td align="center"><table role="presentation" width="620" cellpadding="0" cellspacing="0" style="max-width:620px;background:#0b1729;border:1px solid #164e63;border-radius:18px;overflow:hidden">
<tr><td style="padding:28px 32px;background:#081426;border-bottom:1px solid #164e63">
<div style="color:#22d3ee;font-size:12px;font-weight:bold;letter-spacing:2px">MAINAK.STORE · VISITOR PASS VERIFIED</div>
<h1 style="margin:16px 0 8px;color:#f8fafc;font-size:28px">Welcome to the storefront, {name}.</h1>
<p style="margin:0;color:#94a3b8;font-size:15px">{organization} · {role}</p>
</td></tr>
<tr><td style="padding:28px 32px">
<p style="color:#dbeafe;font-size:16px;line-height:1.65">{framing}</p>
<div style="margin:24px 0;padding:18px;border-left:3px solid #22d3ee;background:#10233a;border-radius:8px">
<div style="color:#22d3ee;font-size:12px;font-weight:bold;letter-spacing:1px">A BUILDER NOTE FOR YOU</div>
<p style="margin:10px 0 0;color:#e2e8f0;font-size:15px;line-height:1.65">{html.escape(insight)}</p>
</div>
<p style="color:#94a3b8;font-size:14px;line-height:1.6">Your pass is active. Explore the catalog, inspect the proof trail, or ask the AI concierge a real engineering question.</p>
<table role="presentation" cellpadding="0" cellspacing="0" style="margin-top:24px">
<tr><td style="padding:6px 8px 6px 0"><a href="{portfolio_url}" style="display:inline-block;padding:12px 18px;background:#22d3ee;color:#07111f;text-decoration:none;font-weight:bold;border-radius:8px">Return to Storefront / AI Concierge</a></td></tr>
<tr><td style="padding:6px 8px 6px 0"><a href="{linkedin_url}" style="display:inline-block;padding:12px 18px;border:1px solid #22d3ee;color:#67e8f9;text-decoration:none;font-weight:bold;border-radius:8px">Connect on LinkedIn</a></td></tr>
<tr><td style="padding:6px 8px 6px 0"><a href="{github_url}" style="display:inline-block;padding:12px 18px;border:1px solid #334155;color:#e2e8f0;text-decoration:none;font-weight:bold;border-radius:8px">Explore GitHub</a></td></tr>
</table>
</td></tr>
<tr><td style="padding:20px 32px;color:#64748b;font-size:12px;border-top:1px solid #164e63">Built by Mainak Sen · AI &amp; Systems Engineering</td></tr>
</table></td></tr></table>
</body></html>"""

    text_body = (
        f"Welcome to the storefront, {visitor['name']}.\n"
        f"{visitor['organization']} · {visitor['visitor_role']}\n\n"
        f"{framing}\n\n"
        f"Builder note: {insight}\n\n"
        f"Return to Storefront / AI Concierge: {portfolio_url}\n"
        f"Connect on LinkedIn: {linkedin_url}\n"
        f"Explore GitHub: {github_url}\n"
    )
    return html_body, text_body


def build_owner_notification_email(
    visitor: dict[str, Any],
    now: datetime | None = None,
) -> tuple[str, str]:
    """Return HTML and plain-text owner alert email bodies."""
    timestamp = now or datetime.now(timezone.utc)
    utc_timestamp = timestamp.astimezone(timezone.utc).isoformat()
    ist_timestamp = timestamp.astimezone(ZoneInfo("Asia/Kolkata")).isoformat()
    fields = {
        "Name": visitor["name"],
        "Contact/Email": visitor["contact"],
        "Organization": visitor["organization"],
        "Visitor Role": visitor["visitor_role"],
        "Visit Count": str(visitor["visit_count"]),
        "Session Token": visitor["session_token"],
        "Timestamp (IST)": ist_timestamp,
        "Timestamp (UTC)": utc_timestamp,
    }
    rows = "".join(
        f"<tr><td style='padding:8px 0;color:#64748b;width:150px'>{html.escape(label)}</td>"
        f"<td style='padding:8px 0;color:#0f172a'>{html.escape(value)}</td></tr>"
        for label, value in fields.items()
    )
    html_body = f"""<!doctype html>
<html><body style="margin:0;background:#f8fafc;color:#0f172a;font-family:Arial,sans-serif">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="padding:32px 12px">
<tr><td align="center"><table role="presentation" width="620" cellpadding="0" cellspacing="0" style="max-width:620px;background:#ffffff;border:1px solid #e2e8f0;border-radius:12px">
<tr><td style="padding:24px 28px;border-bottom:1px solid #e2e8f0"><h1 style="margin:0;font-size:22px">New visitor checked in</h1></td></tr>
<tr><td style="padding:20px 28px"><table role="presentation" width="100%" cellpadding="0" cellspacing="0">{rows}</table></td></tr>
</table></td></tr></table>
</body></html>"""
    text_body = "\n".join(f"{label}: {value}" for label, value in fields.items())
    return html_body, text_body


def _smtp_configured() -> bool:
    return bool(
        settings.smtp_host.strip()
        and settings.smtp_user.strip()
        and settings.smtp_pass.strip()
    )


def _build_message(
    recipient: str,
    subject: str,
    html_body: str,
    text_body: str,
) -> EmailMessage:
    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = settings.mail_from
    message["To"] = recipient
    message.set_content(text_body)
    message.add_alternative(html_body, subtype="html")
    return message


def _send_smtp(message: EmailMessage) -> None:
    with smtplib.SMTP_SSL(
        settings.smtp_host.strip(),
        settings.smtp_port,
        timeout=10,
    ) as smtp:
        smtp.login(settings.smtp_user.strip(), settings.smtp_pass)
        smtp.send_message(message)


async def _send_email(
    recipient: str,
    subject: str,
    html_body: str,
    text_body: str,
) -> bool:
    message = _build_message(recipient, subject, html_body, text_body)
    if _smtp_configured():
        await asyncio.to_thread(_send_smtp, message)
        return True

    if not settings.resend_api_key.strip():
        logger.warning("Email delivery is not configured; email skipped.")
        return False

    payload = {
        "from": settings.mail_from,
        "to": [recipient],
        "subject": subject,
        "html": html_body,
        "text": text_body,
    }
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(
                "https://api.resend.com/emails",
                headers={
                    "Authorization": f"Bearer {settings.resend_api_key}",
                    "Content-Type": "application/json",
                },
                json=payload,
            )
            response.raise_for_status()
        return True
    except Exception:
        logger.exception("Resend email delivery failed for %s.", recipient)
        return False


async def send_welcome_email(visitor: dict[str, Any]) -> bool:
    """Send a visitor welcome email without blocking check-in."""
    if not EMAIL_PATTERN.fullmatch(visitor["contact"]):
        return False
    html_body, text_body = build_welcome_email(visitor)
    try:
        return await _send_email(
            visitor["contact"],
            f"Your MAINAK.STORE pass is verified, {visitor['name']}",
            html_body,
            text_body,
        )
    except Exception:
        logger.exception("Welcome email delivery failed for %s.", visitor["contact"])
        return False


async def send_owner_notification_email(visitor: dict[str, Any]) -> bool:
    """Send an owner alert without blocking check-in."""
    recipient = settings.owner_notify_email.strip() or "mainak1331sen@gmail.com"
    html_body, text_body = build_owner_notification_email(visitor)
    try:
        return await _send_email(
            recipient,
            f"New visitor check-in: {visitor['name']}",
            html_body,
            text_body,
        )
    except Exception:
        logger.exception("Owner notification delivery failed for %s.", recipient)
        return False
