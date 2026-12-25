from django.apps import apps
from django.conf import settings
from django.test import Client, RequestFactory, TestCase
from django.urls import reverse

from apps.core import views


class FoundationCoreTests(TestCase):
    """Smoke tests for ArenaHub project foundation."""

    def setUp(self):
        self.client = Client()
        self.factory = RequestFactory()

    def test_all_modular_apps_are_installed(self):
        expected_labels = {
            "core",
            "accounts",
            "organizations",
            "games",
            "teams",
            "tournaments",
            "registrations",
            "matches",
            "scoring",
            "notifications",
        }
        installed_labels = {app.label for app in apps.get_app_configs()}
        self.assertTrue(expected_labels.issubset(installed_labels))

    def test_custom_user_model_configured(self):
        self.assertEqual(settings.AUTH_USER_MODEL, "accounts.User")

    def test_home_page_renders_successfully(self):
        response = self.client.get(reverse("core:home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "ArenaHub")
        self.assertContains(response, "bootstrap")
        self.assertContains(response, "htmx.org")
        self.assertContains(response, "chart.js")

    def test_home_page_sections_render(self):
        response = self.client.get(reverse("core:home"))
        self.assertContains(response, "Featured")
        self.assertContains(response, "How It Works")
        self.assertContains(response, "Verified tournament organizers")
        self.assertContains(response, "For Players")
        self.assertContains(response, "For Organizers")

    def test_home_page_includes_tournament_and_game_cards(self):
        response = self.client.get(reverse("core:home"))
        self.assertContains(response, "Valorant Champions Circuit")
        self.assertContains(response, "Counter-Strike 2")
        self.assertContains(response, "Apex Esports Circuit")

    def test_health_check_endpoint(self):
        response = self.client.get(reverse("core:health"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {
                "status": "ok",
                "service": "arenahub",
                "database": "ok",
            },
        )

    def test_custom_error_handlers_render_expected_status_codes(self):
        request = self.factory.get("/non-existent-route/")
        self.assertEqual(views.error_400(request).status_code, 400)
        self.assertEqual(views.error_403(request).status_code, 403)
        self.assertEqual(views.error_404(request).status_code, 404)
        self.assertEqual(views.error_500(request).status_code, 500)


class PublicPagesTests(TestCase):
    """Public static-content pages: About, Contact, Privacy, Terms."""

    def setUp(self):
        self.client = Client()

    def test_about_page_renders(self):
        response = self.client.get(reverse("core:about"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Built for fair, structured competitive play")
        self.assertContains(response, "Operating Principles")

    def test_contact_page_renders_with_form(self):
        response = self.client.get(reverse("core:contact"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Send a Message")
        self.assertContains(response, "id_name")
        self.assertContains(response, "id_email")

    def test_contact_form_valid_submission_redirects(self):
        response = self.client.post(
            reverse("core:contact"),
            {
                "name": "Alex Player",
                "email": "alex@example.com",
                "category": "tournament_support",
                "subject": "Bracket question",
                "message": "Could you clarify the tiebreaker rules for the Sovereign Cup group stage?",
            },
        )
        self.assertRedirects(response, reverse("core:contact"))
        follow_up = self.client.get(reverse("core:contact"))
        self.assertContains(follow_up, "reply within one business day")

    def test_contact_form_invalid_submission_re_renders_errors(self):
        response = self.client.post(
            reverse("core:contact"),
            {
                "name": "",
                "email": "not-an-email",
                "category": "general",
                "subject": "",
                "message": "short",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "correct the highlighted fields")

    def test_privacy_policy_renders(self):
        response = self.client.get(reverse("core:privacy"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Privacy Policy")
        self.assertContains(response, "Information We Collect")

    def test_terms_renders(self):
        response = self.client.get(reverse("core:terms"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Terms &amp; Conditions")
        self.assertContains(response, "Acceptance of Terms")
