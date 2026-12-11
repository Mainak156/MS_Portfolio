"""Supabase-backed visitor and event persistence."""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone
from typing import Any

from app.config import settings

try:
    from supabase import Client, create_client
except ImportError:
    Client = Any
    create_client = None


logger = logging.getLogger(__name__)


def _iso_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _normalize_text(value: str) -> str:
    return " ".join(value.split())


def _normalize_contact(contact: str) -> str:
    return contact.strip().casefold()


def _is_valid_email(contact: str) -> bool:
    return "@" in contact


class _MemoryVisitorStore:
    def __init__(self) -> None:
        self.visitors: dict[str, dict[str, Any]] = {}
        self.events: list[dict[str, Any]] = []

    def register(
        self,
        name: str,
        contact: str,
        organization: str,
        visitor_role: str,
        session_token: str = "",
    ) -> dict[str, Any]:
        now = _iso_now()
        existing = next(
            (
                visitor
                for visitor in self.visitors.values()
                if visitor["contact"] == contact
                or (
                    session_token
                    and visitor["session_token"] == session_token
                )
            ),
            None,
        )
        if existing is None:
            session_token = str(uuid.uuid4())
            visitor = {
                "id": str(uuid.uuid4()),
                "session_token": session_token,
                "name": name,
                "contact": contact,
                "organization": organization,
                "visitor_role": visitor_role,
                "visit_count": 1,
                "welcome_email_sent": False,
                "first_seen_at": now,
                "last_seen_at": now,
            }
            self.visitors[session_token] = visitor
        else:
            visitor = existing
            visitor.update(
                {
                    "name": name,
                    "contact": contact,
                    "organization": organization,
                    "visitor_role": visitor_role,
                    "visit_count": visitor["visit_count"] + 1,
                    "last_seen_at": now,
                }
            )

        should_send_welcome = (
            _is_valid_email(contact) and not visitor["welcome_email_sent"]
        )
        if should_send_welcome:
            visitor["welcome_email_sent"] = True
        return {
            **visitor,
            "_welcome_email_needed": should_send_welcome,
        }

    def verify(self, session_token: str) -> dict[str, Any] | None:
        visitor = self.visitors.get(session_token.strip())
        return dict(visitor) if visitor else None

    def log_events(
        self,
        session_token: str,
        events: list[dict[str, Any]],
    ) -> None:
        visitor = self.visitors.get(session_token.strip())
        if visitor is None:
            return
        for event in events:
            self.events.append(
                {
                    "id": str(uuid.uuid4()),
                    "visitor_id": visitor["id"],
                    "session_token": session_token.strip(),
                    "event_type": event["event_type"].strip(),
                    "event_detail": event["event_detail"],
                    "created_at": _iso_now(),
                }
            )

    def list_visitors(
        self,
        event_type: str | None = None,
    ) -> list[dict[str, Any]]:
        visitors = sorted(
            self.visitors.values(),
            key=lambda visitor: visitor["last_seen_at"],
            reverse=True,
        )
        result = []
        for visitor in visitors:
            events = [
                event
                for event in self.events
                if event["visitor_id"] == visitor["id"]
                and (
                    event_type is None
                    or event["event_type"] == event_type
                )
            ]
            events.sort(key=lambda event: event["created_at"], reverse=True)
            event_counts: dict[str, int] = {}
            for event in events:
                event_counts[event["event_type"]] = (
                    event_counts.get(event["event_type"], 0) + 1
                )
            result.append(
                {
                    **visitor,
                    "event_count": len(events),
                    "event_counts": event_counts,
                    "events": events[:10],
                    "recent_events": events[:10],
                }
            )
        return result


class _SupabaseVisitorStore:
    def __init__(self, client: Client) -> None:
        self.client = client

    def _visitor_query(self):
        return self.client.table("visitors")

    def register(
        self,
        name: str,
        contact: str,
        organization: str,
        visitor_role: str,
        session_token: str = "",
    ) -> dict[str, Any]:
        now = _iso_now()
        response = (
            self._visitor_query()
            .select("*")
            .eq("contact", contact)
            .limit(1)
            .execute()
        )
        existing = (response.data or [None])[0]
        if existing is None and session_token:
            response = (
                self._visitor_query()
                .select("*")
                .eq("session_token", session_token)
                .limit(1)
                .execute()
            )
            existing = (response.data or [None])[0]
        if existing is not None:
            visit_count = int(existing.get("visit_count", 1)) + 1
            update = {
                "name": name,
                "contact": contact,
                "organization": organization,
                "visitor_role": visitor_role,
                "visit_count": visit_count,
                "last_seen_at": now,
            }
            response = (
                self._visitor_query()
                .update(update)
                .eq("id", existing["id"])
                .execute()
            )
            visitor = (response.data or [existing])[0]
            visitor.update(update)
        else:
            visitor = {
                "session_token": str(uuid.uuid4()),
                "name": name,
                "contact": contact,
                "organization": organization,
                "visitor_role": visitor_role,
                "visit_count": 1,
                "welcome_email_sent": False,
                "first_seen_at": now,
                "last_seen_at": now,
            }
            response = self._visitor_query().insert(visitor).execute()
            visitor = (response.data or [visitor])[0]

        should_send_welcome = (
            _is_valid_email(contact)
            and not bool(visitor.get("welcome_email_sent", False))
        )
        if should_send_welcome:
            response = (
                self._visitor_query()
                .update({"welcome_email_sent": True})
                .eq("id", visitor["id"])
                .execute()
            )
            visitor["welcome_email_sent"] = True
            if response.data:
                visitor.update(response.data[0])

        return {
            **visitor,
            "_welcome_email_needed": should_send_welcome,
        }

    def verify(self, session_token: str) -> dict[str, Any] | None:
        if not session_token.strip():
            return None
        response = (
            self._visitor_query()
            .select("*")
            .eq("session_token", session_token.strip())
            .limit(1)
            .execute()
        )
        return (response.data or [None])[0]

    def log_events(
        self,
        session_token: str,
        events: list[dict[str, Any]],
    ) -> None:
        visitor = self.verify(session_token)
        if visitor is None or not events:
            return
        rows = [
            {
                "visitor_id": visitor["id"],
                "session_token": session_token.strip(),
                "event_type": event["event_type"].strip(),
                "event_detail": event["event_detail"],
            }
            for event in events
        ]
        self.client.table("visitor_events").insert(rows).execute()

    def list_visitors(
        self,
        event_type: str | None = None,
    ) -> list[dict[str, Any]]:
        response = (
            self._visitor_query()
            .select("*")
            .order("last_seen_at", desc=True)
            .execute()
        )
        visitors = response.data or []
        if not visitors:
            return []

        query = (
            self.client.table("visitor_events")
            .select("visitor_id,event_type,event_detail,created_at")
            .in_("visitor_id", [visitor["id"] for visitor in visitors])
        )
        if event_type:
            query = query.eq("event_type", event_type)
        event_response = query.order("created_at", desc=True).limit(1000).execute()
        events = event_response.data or []

        events_by_visitor: dict[str, list[dict[str, Any]]] = {}
        event_counts_by_visitor: dict[str, dict[str, int]] = {}
        for event in events:
            visitor_id = event["visitor_id"]
            events_by_visitor.setdefault(visitor_id, []).append(event)
            counts = event_counts_by_visitor.setdefault(visitor_id, {})
            counts[event["event_type"]] = counts.get(event["event_type"], 0) + 1

        result = []
        for visitor in visitors:
            visitor_events = events_by_visitor.get(visitor["id"], [])
            result.append(
                {
                    **visitor,
                    "event_count": sum(
                        event_counts_by_visitor.get(visitor["id"], {}).values()
                    ),
                    "event_counts": event_counts_by_visitor.get(visitor["id"], {}),
                    "events": visitor_events[:10],
                    "recent_events": visitor_events[:10],
                }
            )
        return result


_store: _MemoryVisitorStore | _SupabaseVisitorStore | None = None


def init_visitor_db() -> None:
    """Initialize Supabase or an in-memory local development fallback."""
    global _store
    if _store is not None:
        return
    url = settings.supabase_url.strip()
    key = settings.supabase_service_role_key.strip()
    if not url or not key:
        logger.warning(
            "Supabase is not configured; using process-local visitor storage."
        )
        _store = _MemoryVisitorStore()
        return
    if create_client is None:
        raise RuntimeError(
            "The supabase package is required when Supabase is configured."
        )
    _store = _SupabaseVisitorStore(create_client(url, key))


def _require_store() -> _MemoryVisitorStore | _SupabaseVisitorStore:
    if _store is None:
        init_visitor_db()
    assert _store is not None
    return _store


def register_or_update_visitor(
    name: str,
    contact: str,
    organization: str,
    visitor_role: str,
    session_token: str = "",
) -> dict[str, Any]:
    """Register or update a visitor and indicate whether to send a welcome."""
    return _require_store().register(
        _normalize_text(name),
        _normalize_contact(contact),
        _normalize_text(organization),
        _normalize_text(visitor_role),
        session_token.strip(),
    )


def verify_session(session_token: str) -> dict[str, Any] | None:
    if not isinstance(session_token, str) or not session_token.strip():
        return None
    return _require_store().verify(session_token)


def log_visitor_event(
    session_token: str,
    event_type: str,
    detail: str = "",
) -> None:
    """Compatibility helper for the original single-event endpoint."""
    log_visitor_events(
        session_token,
        [
            {
                "event_type": event_type,
                "event_detail": {"detail": detail},
            }
        ],
    )


def log_visitor_events(
    session_token: str,
    events: list[dict[str, Any]],
) -> None:
    """Insert a batch of events for an authenticated visitor."""
    _require_store().log_events(session_token, events)


def list_visitors(event_type: str | None = None) -> list[dict[str, Any]]:
    """Return visitors newest-first with event counts and recent events."""
    return _require_store().list_visitors(event_type)
