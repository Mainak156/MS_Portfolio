from unittest import TestCase
from unittest.mock import AsyncMock, MagicMock, patch

from fastapi.testclient import TestClient

from app.main import app
from app.models import ProfileData


class VisitorEndpointIntegrationTests(TestCase):
    def test_visitors_endpoint_runs_welcome_and_owner_emails_in_background(self) -> None:
        profile = ProfileData(
            name="Test",
            headline="Engineer",
            graduation_year=2027,
            email="test@example.com",
            phone="",
            location="",
            github_url="",
            linkedin_url="",
            instagram_url="",
            elevator_pitch="",
            skills_grouped={},
            languages=[],
            featured_items=[],
            secondary_items=[],
            archive_entries=[],
        )
        engine = MagicMock()
        engine.index_knowledge_base.return_value = {}
        visitor = {
            "session_token": "session-token",
            "name": "Mainak",
            "contact": "mainak@example.com",
            "organization": "Example Co",
            "visitor_role": "Tech Recruiter",
            "visit_count": 1,
            "welcome_email_sent": True,
            "_welcome_email_needed": True,
        }
        email_task = AsyncMock(return_value=True)
        owner_email_task = AsyncMock(return_value=True)

        with (
            patch("app.main.init_visitor_db"),
            patch("app.main.get_profile_data", return_value=profile),
            patch("app.main.PortfolioRAGEngine", return_value=engine),
            patch(
                "app.main.register_or_update_visitor",
                return_value=visitor,
            ),
            patch("app.main.send_welcome_email", email_task),
            patch("app.main.send_owner_notification_email", owner_email_task),
        ):
            with TestClient(app) as client:
                response = client.post(
                    "/api/visitors",
                    json={
                        "name": "Mainak",
                        "contact": "mainak@example.com",
                        "organization": "Example Co",
                        "visitor_role": "Tech Recruiter",
                    },
                )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["session_token"], "session-token")
        email_task.assert_awaited_once()
        owner_email_task.assert_awaited_once()
