from unittest import TestCase
from unittest.mock import AsyncMock, MagicMock, patch

from app.email_service import (
    build_owner_notification_email,
    build_welcome_email,
    send_owner_notification_email,
    send_welcome_email,
)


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

    def test_gmail_smtp_sends_welcome_and_owner_emails(self) -> None:
        smtp = MagicMock()
        context = MagicMock()
        context.__enter__.return_value = smtp
        context.__exit__.return_value = None
        visitor = {
            "session_token": "fresh-session-token",
            "name": "Mainak",
            "organization": "Example Co",
            "visitor_role": "Tech Recruiter",
            "contact": "mainak@example.com",
            "visit_count": 1,
        }

        with (
            patch("app.email_service.settings.smtp_host", "smtp.gmail.com"),
            patch("app.email_service.settings.smtp_port", 465),
            patch("app.email_service.settings.smtp_user", "sender@gmail.com"),
            patch("app.email_service.settings.smtp_pass", "secret"),
            patch("app.email_service.settings.owner_notify_email", "mainak1331sen@gmail.com"),
            patch("app.email_service.smtplib.SMTP_SSL", return_value=context),
        ):
            import asyncio

            self.assertTrue(asyncio.run(send_welcome_email(visitor)))
            self.assertTrue(asyncio.run(send_owner_notification_email(visitor)))

        self.assertEqual(smtp.send_message.call_count, 2)
        recipients = [
            call.args[0]["To"]
            for call in smtp.send_message.call_args_list
        ]
        self.assertEqual(
            recipients,
            ["mainak@example.com", "mainak1331sen@gmail.com"],
        )

    def test_resend_api_is_an_optional_fallback(self) -> None:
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
            patch("app.email_service.settings.smtp_host", ""),
            patch("app.email_service.settings.resend_api_key", "re_test"),
            patch("app.email_service.httpx.AsyncClient", return_value=context),
        ):
            import asyncio

            self.assertTrue(asyncio.run(send_welcome_email(visitor)))
            client.post.assert_awaited_once()

        response.raise_for_status.side_effect = RuntimeError("Resend unavailable")
        with (
            patch("app.email_service.settings.smtp_host", ""),
            patch("app.email_service.settings.resend_api_key", "re_test"),
            patch("app.email_service.httpx.AsyncClient", return_value=context),
        ):
            import asyncio

            self.assertFalse(asyncio.run(send_welcome_email(visitor)))

    def test_owner_notification_contains_required_visitor_details(self) -> None:
        html_body, text_body = build_owner_notification_email(
            {
                "session_token": "fresh-session-token",
                "name": "Mainak",
                "organization": "Example Co",
                "visitor_role": "Tech Recruiter",
                "contact": "mainak@example.com",
                "visit_count": 2,
            }
        )

        for value in (
            "Mainak",
            "mainak@example.com",
            "Example Co",
            "Tech Recruiter",
            "2",
            "fresh-session-token",
            "Timestamp (IST)",
            "Timestamp (UTC)",
        ):
            self.assertIn(value, html_body)
            self.assertIn(value, text_body)
