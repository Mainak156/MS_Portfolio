from unittest import TestCase
from unittest.mock import AsyncMock, MagicMock, patch

from app.email_service import build_welcome_email, send_welcome_email


class EmailServiceTests(TestCase):
    def test_welcome_email_contains_personalization_and_ctas(self) -> None:
        html_body, text_body = build_welcome_email(
            {
                "name": "Mainak",
                "organization": "Example Co",
                "visitor_role": "Tech Recruiter",
                "contact": "mainak@example.com",
            }
        )

        self.assertIn("Welcome to the storefront, Mainak.", html_body)
        self.assertIn("Example Co", html_body)
        self.assertIn("Connect on LinkedIn", html_body)
        self.assertIn("Return to Storefront / AI Concierge", html_body)
        self.assertIn("Explore GitHub", html_body)
        self.assertIn("Welcome to the storefront, Mainak.", text_body)

    def test_resend_api_is_called_and_delivery_errors_are_caught(self) -> None:
        response = MagicMock()
        response.raise_for_status.return_value = None
        client = MagicMock()
        client.post = AsyncMock(return_value=response)
        context = MagicMock()
        context.__aenter__ = AsyncMock(return_value=client)
        context.__aexit__ = AsyncMock(return_value=None)

        visitor = {
            "name": "Mainak",
            "organization": "Example Co",
            "visitor_role": "Tech Recruiter",
            "contact": "mainak@example.com",
        }
        with (
            patch("app.email_service.settings.resend_api_key", "re_test"),
            patch("app.email_service.httpx.AsyncClient", return_value=context),
        ):
            import asyncio

            self.assertTrue(asyncio.run(send_welcome_email(visitor)))
            client.post.assert_awaited_once()

        response.raise_for_status.side_effect = RuntimeError("Resend unavailable")
        with (
            patch("app.email_service.settings.resend_api_key", "re_test"),
            patch("app.email_service.httpx.AsyncClient", return_value=context),
        ):
            import asyncio

            self.assertFalse(asyncio.run(send_welcome_email(visitor)))
