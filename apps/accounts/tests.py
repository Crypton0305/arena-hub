import re
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.signing import dumps
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import OrganizerApplication, PlayerGameID
from apps.accounts.services import send_verification_email
from apps.organizations.models import Organization, OrganizationMembership

User = get_user_model()


class AuthFlowTests(TestCase):
    """Registration, login, logout, email verification, and password reset/change."""

    def setUp(self):
        self.client = Client()
        self.login_url = reverse("accounts:login")
        self.register_url = reverse("accounts:register")
        self.user = User.objects.create_user(
            username="player_alex",
            email="alex@example.com",
            password="StrongTestPass!123",
        )

    def test_login_page_renders(self):
        response = self.client.get(self.login_url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Welcome Back")

    def test_login_with_username_and_email_redirects_to_dashboard(self):
        response = self.client.post(
            self.login_url,
            {"username": "player_alex", "password": "StrongTestPass!123", "remember_me": "on"},
        )
        self.assertRedirects(response, reverse("accounts:dashboard"))
        self.assertIn("_auth_user_id", self.client.session)

        self.client.post(reverse("accounts:logout"))
        response = self.client.post(
            self.login_url,
            {"username": "alex@example.com", "password": "StrongTestPass!123"},
        )
        self.assertRedirects(response, reverse("accounts:dashboard"))

    def test_login_rejects_open_redirect(self):
        response = self.client.post(
            self.login_url,
            {
                "username": "player_alex",
                "password": "StrongTestPass!123",
                "next": "https://evil.example.com/phish",
            },
        )
        self.assertRedirects(response, reverse("accounts:dashboard"))

    def test_register_creates_user_and_sends_verification_email(self):
        mail.outbox.clear()
        response = self.client.post(
            self.register_url,
            {
                "username": "new_organizer",
                "email": "Org@Example.com",
                "role": User.Role.ORGANIZER,
                "password1": "StrongTestPass!123",
                "password2": "StrongTestPass!123",
                "accept_terms": "on",
            },
        )
        self.assertRedirects(response, reverse("accounts:dashboard"))
        created = User.objects.get(username="new_organizer")
        self.assertEqual(created.role, User.Role.ORGANIZER)
        self.assertFalse(created.email_verified)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("Verify your ArenaHub email", mail.outbox[0].subject)

    def test_email_verification_valid_invalid_and_expired_tokens(self):
        mail.outbox.clear()
        send_verification_email(
            type("Req", (), {"build_absolute_uri": lambda self, path: f"http://testserver{path}"})(),
            self.user,
        )
        self.assertEqual(len(mail.outbox), 1)
        match = re.search(r"/accounts/verify-email/([^/\s]+)/", mail.outbox[0].body)
        self.assertIsNotNone(match)
        token = match.group(1)

        # Valid token verifies user
        response = self.client.get(reverse("accounts:verify_email", args=[token]))
        self.assertRedirects(response, reverse("accounts:login"))
        self.user.refresh_from_db()
        self.assertTrue(self.user.email_verified)

        # Tampered token fails cleanly
        response = self.client.get(
            reverse("accounts:verify_email", args=["tampered-token"]), follow=True
        )
        self.assertContains(response, "invalid")

        # Expired token fails cleanly
        expired = dumps(
            {"uid": self.user.pk, "email": self.user.email},
            salt="arenahub.email.verification.v1",
        )
        with override_settings(EMAIL_VERIFICATION_MAX_AGE=-10):
            response = self.client.get(
                reverse("accounts:verify_email", args=[expired]), follow=True
            )
            self.assertContains(response, "expired")

    def test_password_change_flow(self):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("accounts:password_change"),
            {
                "old_password": "StrongTestPass!123",
                "new_password1": "BrandNewPass!456",
                "new_password2": "BrandNewPass!456",
            },
        )
        self.assertRedirects(response, reverse("accounts:password_change_done"))
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("BrandNewPass!456"))

    def test_password_reset_flow(self):
        mail.outbox.clear()
        response = self.client.post(
            reverse("accounts:password_reset"),
            {"email": "alex@example.com"},
        )
        self.assertRedirects(response, reverse("accounts:password_reset_done"))
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("password-reset/confirm/", mail.outbox[0].body)

    def test_logout_requires_post(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(reverse("accounts:logout")).status_code, 405)
        response = self.client.post(reverse("accounts:logout"))
        self.assertEqual(response.status_code, 302)
        self.assertNotIn("_auth_user_id", self.client.session)


class ProfileAndGameIDTests(TestCase):
    """Profile editing, email-change re-verification, and game-specific IDs."""

    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username="pro_gamer",
            email="pro@example.com",
            password="StrongTestPass!123",
            email_verified=True,
        )
        self.other_user = User.objects.create_user(
            username="other_gamer",
            email="other@example.com",
            password="StrongTestPass!123",
        )
        self.client.force_login(self.user)

    def test_profile_edit_updates_fields_and_resets_verification_on_email_change(self):
        mail.outbox.clear()
        response = self.client.post(
            reverse("accounts:profile_edit"),
            {
                "first_name": "Alex",
                "last_name": "Mercer",
                "display_name": "AlexM",
                "email": "newpro@example.com",
                "country": "Pakistan",
                "phone_number": "+92 300 1234567",
                "discord_handle": "alexm#1234",
                "bio": "Competitive Valorant IGL.",
            },
        )
        self.assertRedirects(response, reverse("accounts:profile"))
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, "Alex")
        self.assertEqual(self.user.country, "Pakistan")
        self.assertEqual(self.user.discord_handle, "alexm#1234")
        self.assertFalse(self.user.email_verified)
        self.assertEqual(len(mail.outbox), 1)

    def test_game_id_add_unique_and_delete_own_only(self):
        response = self.client.post(
            reverse("accounts:game_id_add"),
            {"game": "valorant", "in_game_id": "AlexM#NA1"},
        )
        self.assertRedirects(response, reverse("accounts:profile"))
        game_id = PlayerGameID.objects.get(user=self.user, game="valorant")
        self.assertEqual(game_id.in_game_id, "AlexM#NA1")

        # Duplicate game for same user rejected with form validation error
        dup = self.client.post(
            reverse("accounts:game_id_add"),
            {"game": "valorant", "in_game_id": "SecondID#123"},
        )
        self.assertEqual(dup.status_code, 200)
        self.assertContains(dup, "already have an ID")
        self.assertEqual(PlayerGameID.objects.filter(user=self.user).count(), 1)

        # Another user's game ID cannot be deleted (404)
        other_gid = PlayerGameID.objects.create(
            user=self.other_user, game="cs2", in_game_id="Other#1"
        )
        self.assertEqual(
            self.client.get(reverse("accounts:game_id_delete", args=[other_gid.pk])).status_code,
            404,
        )

        # Own game ID deletes on POST
        delete_resp = self.client.post(reverse("accounts:game_id_delete", args=[game_id.pk]))
        self.assertRedirects(delete_resp, reverse("accounts:profile"))
        self.assertFalse(PlayerGameID.objects.filter(pk=game_id.pk).exists())


class OrganizerAndPermissionTests(TestCase):
    """Server-side RBAC: players, organizers (org-scoped), and platform admins."""

    def setUp(self):
        self.client = Client()
        self.player = User.objects.create_user(
            username="solo_player",
            email="player@example.com",
            password="StrongTestPass!123",
            role=User.Role.PLAYER,
        )
        self.org_owner = User.objects.create_user(
            username="org_owner",
            email="owner@example.com",
            password="StrongTestPass!123",
            role=User.Role.ORGANIZER,
        )
        self.other_owner = User.objects.create_user(
            username="other_owner",
            email="other_owner@example.com",
            password="StrongTestPass!123",
            role=User.Role.ORGANIZER,
        )
        self.platform_admin = User.objects.create_user(
            username="platform_admin",
            email="admin@example.com",
            password="StrongTestPass!123",
            role=User.Role.ADMIN,
            is_staff=True,
        )

        self.org_a = Organization.objects.create(
            name="Apex Circuit", slug="apex-circuit", created_by=self.org_owner
        )
        OrganizationMembership.objects.create(
            organization=self.org_a,
            user=self.org_owner,
            role=OrganizationMembership.OrgRole.OWNER,
        )

        self.org_b = Organization.objects.create(
            name="Vanguard League", slug="vanguard-league", created_by=self.other_owner
        )
        OrganizationMembership.objects.create(
            organization=self.org_b,
            user=self.other_owner,
            role=OrganizationMembership.OrgRole.OWNER,
        )

    def test_anonymous_redirected_from_protected_views(self):
        for url in [
            reverse("accounts:dashboard"),
            reverse("accounts:profile"),
            reverse("accounts:organizer_dashboard"),
            reverse("accounts:organization_manage", kwargs={"slug": self.org_a.slug}),
            reverse("accounts:admin_panel"),
        ]:
            response = self.client.get(url)
            self.assertEqual(response.status_code, 302)
            self.assertIn(reverse("accounts:login"), response["Location"])

    def test_player_cannot_access_organizer_or_admin_management_urls(self):
        self.client.force_login(self.player)
        self.assertEqual(
            self.client.get(
                reverse("accounts:organization_manage", kwargs={"slug": self.org_a.slug})
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.get(
                reverse("accounts:member_add", kwargs={"slug": self.org_a.slug})
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.get(reverse("accounts:admin_panel")).status_code, 403
        )

    def test_organizer_can_manage_own_org_but_gets_403_on_other_org_and_admin(self):
        self.client.force_login(self.org_owner)

        # Own organization -> 200
        own = self.client.get(
            reverse("accounts:organization_manage", kwargs={"slug": self.org_a.slug})
        )
        self.assertEqual(own.status_code, 200)

        # Direct URL access to another organization -> 403 Forbidden
        other = self.client.get(
            reverse("accounts:organization_manage", kwargs={"slug": self.org_b.slug})
        )
        self.assertEqual(other.status_code, 403)
        other_add = self.client.get(
            reverse("accounts:member_add", kwargs={"slug": self.org_b.slug})
        )
        self.assertEqual(other_add.status_code, 403)

        # Admin panel -> 403 Forbidden
        self.assertEqual(
            self.client.get(reverse("accounts:admin_panel")).status_code, 403
        )

    def test_platform_admin_can_manage_any_organization_and_admin_panel(self):
        self.client.force_login(self.platform_admin)
        self.assertEqual(self.client.get(reverse("accounts:admin_panel")).status_code, 200)
        self.assertEqual(
            self.client.get(
                reverse("accounts:organization_manage", kwargs={"slug": self.org_a.slug})
            ).status_code,
            200,
        )
        self.assertEqual(
            self.client.get(
                reverse("accounts:organization_manage", kwargs={"slug": self.org_b.slug})
            ).status_code,
            200,
        )

    def test_organizer_application_approval_provisions_org_and_owner_membership(self):
        self.client.force_login(self.player)
        apply_resp = self.client.post(
            reverse("accounts:organizer_apply"),
            {
                "organization_name": "Nova Esports",
                "region": "Global",
                "description": "We organize seasonal grassroots and semi-pro esports brackets across multiple competitive games.",
            },
        )
        self.assertRedirects(apply_resp, reverse("accounts:organizer_dashboard"))
        application = OrganizerApplication.objects.get(organization_name="Nova Esports")
        self.assertEqual(application.status, OrganizerApplication.Status.PENDING)

        # Admin approves application
        self.client.force_login(self.platform_admin)
        approve_resp = self.client.post(
            reverse("accounts:admin_applications"),
            {
                "application_id": application.pk,
                "action": "approve",
                "review_notes": "Verified community organizer.",
            },
        )
        self.assertRedirects(approve_resp, reverse("accounts:admin_applications"))

        application.refresh_from_db()
        self.player.refresh_from_db()
        self.assertEqual(application.status, OrganizerApplication.Status.APPROVED)
        self.assertEqual(self.player.role, User.Role.ORGANIZER)
        self.assertTrue(Organization.objects.filter(name="Nova Esports").exists())
        self.assertTrue(self.player.has_organizer_access)

    def test_player_can_also_belong_to_an_organization(self):
        OrganizationMembership.objects.create(
            organization=self.org_a,
            user=self.player,
            role=OrganizationMembership.OrgRole.MEMBER,
        )
        self.player.refresh_from_db()
        self.assertEqual(self.player.role, User.Role.PLAYER)
        self.assertEqual(self.player.org_memberships.count(), 1)


class SuspensionSecurityTests(TestCase):
    """Suspension blocks login and terminates active sessions immediately."""

    def setUp(self):
        self.client = Client()
        self.admin = User.objects.create_user(
            username="super_admin",
            email="super@example.com",
            password="StrongTestPass!123",
            role=User.Role.ADMIN,
            is_staff=True,
            is_superuser=True,
        )
        self.target = User.objects.create_user(
            username="rule_breaker",
            email="breaker@example.com",
            password="StrongTestPass!123",
            role=User.Role.PLAYER,
        )

    def test_admin_suspends_user_terminates_live_session_and_blocks_login(self):
        # Target logs in first with their own live session
        target_client = Client()
        admin_client = Client()
        target_client.force_login(self.target)
        self.assertEqual(target_client.get(reverse("accounts:dashboard")).status_code, 200)

        # Admin suspends target
        admin_client.force_login(self.admin)
        resp = admin_client.post(
            reverse("accounts:admin_user_suspend", kwargs={"pk": self.target.pk}),
            {"action": "suspend", "reason": "Repeated match-fixing violations."},
        )
        self.assertRedirects(
            resp, reverse("accounts:admin_user_detail", kwargs={"pk": self.target.pk})
        )
        self.target.refresh_from_db()
        self.assertTrue(self.target.is_suspended)

        # Suspended user's already-live session is immediately terminated on next request
        next_req = target_client.get(reverse("accounts:dashboard"))
        self.assertRedirects(next_req, reverse("accounts:suspended"))
        self.assertNotIn("_auth_user_id", target_client.session)

        # Suspended user cannot log back in
        login_attempt = target_client.post(
            reverse("accounts:login"),
            {"username": "rule_breaker", "password": "StrongTestPass!123"},
        )
        self.assertEqual(login_attempt.status_code, 200)
        self.assertContains(login_attempt, "suspended")

        # Admin reactivates user -> login works again
        admin_client.post(
            reverse("accounts:admin_user_suspend", kwargs={"pk": self.target.pk}),
            {"action": "reactivate"},
        )
        self.target.refresh_from_db()
        self.assertFalse(self.target.is_suspended)

        relogin = target_client.post(
            reverse("accounts:login"),
            {"username": "rule_breaker", "password": "StrongTestPass!123"},
        )
        self.assertRedirects(relogin, reverse("accounts:dashboard"))

    def test_admin_cannot_suspend_themselves(self):
        self.client.force_login(self.admin)
        self.client.post(
            reverse("accounts:admin_user_suspend", kwargs={"pk": self.admin.pk}),
            {"action": "suspend", "reason": "Self suspend attempt"},
        )
        self.admin.refresh_from_db()
        self.assertFalse(self.admin.is_suspended)
