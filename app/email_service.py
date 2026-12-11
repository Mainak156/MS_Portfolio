"""Transactional welcome email delivery through Resend."""

from __future__ import annotations

import html
import logging
import random
from typing import Any

import httpx

from app.config import settings


logger = logging.getLogger(__name__)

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


async def send_welcome_email(visitor: dict[str, Any]) -> bool:
    """Send a welcome email without allowing delivery failures to break check-in."""
    if not settings.resend_api_key.strip():
        logger.warning("RESEND_API_KEY is not configured; welcome email skipped.")
        return False

    html_body, text_body = build_welcome_email(visitor)
    payload = {
        "from": settings.mail_from,
        "to": [visitor["contact"]],
        "subject": f"Your MAINAK.STORE pass is verified, {visitor['name']}",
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
        logger.exception("Welcome email delivery failed for %s.", visitor["contact"])
        return False
