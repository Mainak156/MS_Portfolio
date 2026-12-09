"""Local SQLite storage for storefront visitors."""

from __future__ import annotations

import json
import sqlite3
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.config import settings


def _db_path() -> Path:
    return Path(settings.visitor_db_path)


def _connect() -> sqlite3.Connection:
    db_path = _db_path()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(db_path, timeout=10)
    connection.row_factory = sqlite3.Row
    return connection


@contextmanager
def _database() -> Iterator[sqlite3.Connection]:
    connection = _connect()
    try:
        with connection:
            yield connection
    finally:
        connection.close()


def _iso_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _normalize_name(name: str) -> str:
    return " ".join(name.split())


def _normalize_contact(contact: str) -> str:
    return contact.strip().casefold()


def _normalize_organization(organization: str) -> str:
    return " ".join(organization.split())


def _normalize_role(visitor_role: str) -> str:
    return " ".join(visitor_role.split())


def _row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    visitor = dict(row)
    try:
        events = json.loads(visitor.get("events_json") or "[]")
    except json.JSONDecodeError:
        events = []
    visitor["events"] = events if isinstance(events, list) else []
    visitor.pop("events_json", None)
    return visitor


def init_visitor_db() -> None:
    """Create the visitor table and its indexes when the app starts."""
    with _database() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS visitors (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_token TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                contact TEXT NOT NULL,
                organization TEXT NOT NULL,
                visitor_role TEXT NOT NULL,
                visit_count INTEGER NOT NULL DEFAULT 1,
                first_seen_at TEXT NOT NULL,
                last_seen_at TEXT NOT NULL,
                events_json TEXT NOT NULL DEFAULT '[]'
            )
            """
        )
        connection.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS visitors_session_token "
            "ON visitors(session_token)"
        )
        connection.execute(
            "CREATE INDEX IF NOT EXISTS visitors_contact "
            "ON visitors(contact)"
        )


def register_or_update_visitor(
    name: str,
    contact: str,
    organization: str,
    visitor_role: str,
) -> dict[str, Any]:
    """Register a visitor or update the existing record for their contact."""
    normalized_name = _normalize_name(name)
    normalized_contact = _normalize_contact(contact)
    normalized_org = _normalize_organization(organization)
    normalized_role = _normalize_role(visitor_role)
    now = _iso_now()

    with _database() as connection:
        connection.execute("BEGIN IMMEDIATE")
        row = connection.execute(
            "SELECT * FROM visitors WHERE contact = ? ORDER BY id LIMIT 1",
            (normalized_contact,),
        ).fetchone()

        if row is None:
            session_token = str(uuid.uuid4())
            connection.execute(
                """
                INSERT INTO visitors (
                    session_token, name, contact, organization, visitor_role,
                    visit_count, first_seen_at, last_seen_at, events_json
                ) VALUES (?, ?, ?, ?, ?, 1, ?, ?, '[]')
                """,
                (
                    session_token,
                    normalized_name,
                    normalized_contact,
                    normalized_org,
                    normalized_role,
                    now,
                    now,
                ),
            )
        else:
            session_token = str(row["session_token"])
            connection.execute(
                """
                UPDATE visitors
                SET name = ?, organization = ?, visitor_role = ?,
                    visit_count = visit_count + 1, last_seen_at = ?
                WHERE id = ?
                """,
                (
                    normalized_name,
                    normalized_org,
                    normalized_role,
                    now,
                    row["id"],
                ),
            )

    visitor = verify_session(session_token)
    if visitor is None:
        raise RuntimeError("Visitor registration did not produce a valid session.")
    return {
        "session_token": visitor["session_token"],
        "name": visitor["name"],
        "contact": visitor["contact"],
        "organization": visitor["organization"],
        "visitor_role": visitor["visitor_role"],
        "visit_count": visitor["visit_count"],
    }


def verify_session(session_token: str) -> dict[str, Any] | None:
    """Return a visitor profile for a valid session token."""
    if not isinstance(session_token, str) or not session_token.strip():
        return None
    with _database() as connection:
        row = connection.execute(
            "SELECT * FROM visitors WHERE session_token = ?",
            (session_token.strip(),),
        ).fetchone()
    return _row_to_dict(row) if row is not None else None


def log_visitor_event(
    session_token: str,
    event_type: str,
    detail: str = "",
) -> None:
    """Append an interaction to a visitor's event list."""
    visitor = verify_session(session_token)
    if visitor is None:
        return

    event = {
        "type": event_type.strip(),
        "detail": detail.strip(),
        "at": _iso_now(),
    }
    events = visitor["events"]
    events.append(event)

    with _database() as connection:
        connection.execute(
            "UPDATE visitors SET events_json = ? WHERE session_token = ?",
            (json.dumps(events, ensure_ascii=False), session_token.strip()),
        )


def list_visitors() -> list[dict[str, Any]]:
    """Return every visitor record in newest-first order."""
    with _database() as connection:
        rows = connection.execute(
            "SELECT * FROM visitors ORDER BY last_seen_at DESC, id DESC"
        ).fetchall()
    return [_row_to_dict(row) for row in rows]
