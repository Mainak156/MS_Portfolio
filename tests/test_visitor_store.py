from types import SimpleNamespace
from unittest import TestCase

from app.visitor_store import _MemoryVisitorStore, _SupabaseVisitorStore


class FakeVisitorsTable:
    def __init__(self, existing: dict | None = None) -> None:
        self.existing = existing
        self.inserted = []
        self.updated = []
        self.operation = ""
        self.payload = {}
        self.filters = {}

    def select(self, *_args) -> "FakeVisitorsTable":
        self.operation = "select"
        return self

    def eq(self, column: str, value: str) -> "FakeVisitorsTable":
        self.filters[column] = value
        return self

    def limit(self, _count: int) -> "FakeVisitorsTable":
        return self

    def insert(self, payload: dict) -> "FakeVisitorsTable":
        self.operation = "insert"
        self.payload = payload
        return self

    def update(self, payload: dict) -> "FakeVisitorsTable":
        self.operation = "update"
        self.payload = payload
        return self

    def execute(self):
        if self.operation == "select":
            matches_contact = (
                self.filters.get("contact") == (self.existing or {}).get("contact")
            )
            matches_token = (
                self.filters.get("session_token")
                == (self.existing or {}).get("session_token")
            )
            data = [self.existing] if self.existing and (
                matches_contact or matches_token
            ) else []
            return SimpleNamespace(data=data)
        if self.operation == "insert":
            inserted = {
                "id": "visitor-id",
                **self.payload,
            }
            self.inserted.append(inserted)
            self.existing = inserted
            return SimpleNamespace(data=[inserted])
        updated = {
            **(self.existing or {}),
            **self.payload,
            "id": self.filters.get("id", "visitor-id"),
        }
        self.existing = updated
        self.updated.append(updated)
        return SimpleNamespace(data=[updated])


class FakeSupabase:
    def __init__(self, existing: dict | None = None) -> None:
        self.visitors = FakeVisitorsTable(existing)
        self.events = []

    def table(self, name: str) -> FakeVisitorsTable:
        if name == "visitors":
            return self.visitors
        raise AssertionError(f"Unexpected table: {name}")


class VisitorStoreTests(TestCase):
    def test_new_visitor_is_registered_and_marked_for_welcome_email(self) -> None:
        store = _SupabaseVisitorStore(FakeSupabase())

        visitor = store.register(
            "Mainak Sen",
            "mainak@example.com",
            "SRMIST",
            "Tech Recruiter",
        )

        self.assertEqual(visitor["visit_count"], 1)
        self.assertTrue(visitor["welcome_email_sent"])
        self.assertTrue(visitor["_welcome_email_needed"])

    def test_existing_session_token_is_replaced_when_contact_changes(self) -> None:
        existing = {
            "id": "visitor-id",
            "session_token": "existing-token",
            "name": "Old Name",
            "contact": "old@example.com",
            "organization": "Old Org",
            "visitor_role": "Fellow Builder",
            "visit_count": 2,
            "welcome_email_sent": True,
            "first_seen_at": "2026-01-01T00:00:00+00:00",
            "last_seen_at": "2026-01-01T00:00:00+00:00",
        }
        store = _SupabaseVisitorStore(FakeSupabase(existing))

        visitor = store.register(
            "New Name",
            "new@example.com",
            "New Org",
            "Tech Recruiter",
            session_token="existing-token",
        )

        self.assertEqual(visitor["visit_count"], 1)
        self.assertEqual(visitor["contact"], "new@example.com")
        self.assertNotEqual(visitor["session_token"], "existing-token")

    def test_existing_visitor_increments_count_and_sends_if_not_sent(self) -> None:
        existing = {
            "id": "visitor-id",
            "session_token": "existing-token",
            "name": "Old Name",
            "contact": "mainak@example.com",
            "organization": "Old Org",
            "visitor_role": "Fellow Builder",
            "visit_count": 3,
            "welcome_email_sent": False,
            "first_seen_at": "2026-01-01T00:00:00+00:00",
            "last_seen_at": "2026-01-01T00:00:00+00:00",
        }
        store = _SupabaseVisitorStore(FakeSupabase(existing))

        visitor = store.register(
            "New Name",
            "mainak@example.com",
            "New Org",
            "Tech Recruiter",
        )

        self.assertEqual(visitor["visit_count"], 4)
        self.assertEqual(visitor["name"], "New Name")
        self.assertNotEqual(visitor["session_token"], "existing-token")
        self.assertTrue(visitor["_welcome_email_needed"])

    def test_memory_store_issues_a_new_token_for_every_check_in(self) -> None:
        store = _MemoryVisitorStore()
        first = store.register(
            "Mainak",
            "mainak@example.com",
            "SRMIST",
            "Tech Recruiter",
        )
        second = store.register(
            "Mainak",
            "mainak@example.com",
            "SRMIST",
            "Tech Recruiter",
            session_token=first["session_token"],
        )

        self.assertNotEqual(first["session_token"], second["session_token"])
        self.assertEqual(second["visit_count"], 2)
        self.assertIsNotNone(store.verify(second["session_token"]))
        self.assertIsNone(store.verify(first["session_token"]))
