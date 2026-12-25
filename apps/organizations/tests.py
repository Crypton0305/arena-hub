"""Tests for organization creation, profile editing, staff invitations, and permissions."""

from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from apps.organizations.models import (
    Organization,
    OrganizationInvitation,
    OrganizationMembership,
)

User = get_user_model()


class OrganizationAccessTests(TestCase):
    """Server-side access control on organization management URLs."""

    def setUp(self):
        self.client = Client()
        self.player = User.objects.create_user(
            username="player", email="p@example.com", password="StrongTestPass!123"
        )
        self.owner = User.objects.create_user(
            username="owner", email="o@example.com", password="StrongTestPass!123",
            role=User.Role.ORGANIZER,
        )
        self.manager = User.objects.create_user(
            username="manager", email="m@example.com", password="StrongTestPass!123"
        )
        self.member = User.objects.create_user(
            username="member", email="mem@example.com", password="StrongTestPass!123"
        )
        self.stranger = User.objects.create_user(
            username="stranger", email="s@example.com", password="StrongTestPass!123",
            role=User.Role.ORGANIZER,
        )
        self.admin = User.objects.create_user(
            username="admin", email="a@example.com", password="StrongTestPass!123",
            role=User.Role.ADMIN, is_staff=True,
        )
        self.org = Organization.objects.create(
            name="Apex Circuit", slug="apex-circuit", created_by=self.owner
        )
        for user, role in [
            (self.owner, OrganizationMembership.OrgRole.OWNER),
            (self.manager, OrganizationMembership.OrgRole.MANAGER),
            (self.member, OrganizationMembership.OrgRole.MEMBER),
        ]:
            OrganizationMembership.objects.create(
                organization=self.org, user=user, role=role
            )

    def test_anonymous_redirected_from_management(self):
        response = self.client.get(reverse("organizations:edit", args=["apex-circuit"]))
        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response["Location"])

    def test_player_and_stranger_get_403_on_management(self):
        for user in (self.player, self.stranger):
            self.client.force_login(user)
            self.assertEqual(
                self.client.get(reverse("organizations:edit", args=["apex-circuit"])).status_code,
                403,
            )

    def test_owner_manager_and_admin_can_manage(self):
        for user, expected_owner in [(self.owner, True), (self.manager, False), (self.admin, True)]:
            self.client.force_login(user)
            response = self.client.get(reverse("organizations:edit", args=["apex-circuit"]))
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.context["is_owner"], expected_owner)
        self.client.force_login(self.member)
        self.assertEqual(
            self.client.get(reverse("organizations:edit", args=["apex-circuit"])).status_code,
            403,
        )


class OrganizationCreationTests(TestCase):
    """Creation flows: organizers create directly, players via application."""

    def setUp(self):
        self.client = Client()
        self.organizer = User.objects.create_user(
            username="org_new", email="on@example.com", password="StrongTestPass!123",
            role=User.Role.ORGANIZER,
        )
        self.player = User.objects.create_user(
            username="p_new", email="pn@example.com", password="StrongTestPass!123"
        )

    def test_organizer_creates_organization_and_becomes_owner(self):
        self.client.force_login(self.organizer)
        response = self.client.post(
            reverse("organizations:create"),
            {"name": "Nova Collective", "region": "Global", "tagline": "Rise together"},
        )
        org = Organization.objects.get(name="Nova Collective")
        self.assertRedirects(response, reverse("organizations:edit", args=[org.slug]))
        self.assertFalse(org.is_verified)
        membership = OrganizationMembership.objects.get(organization=org, user=self.organizer)
        self.assertEqual(membership.role, OrganizationMembership.OrgRole.OWNER)

    def test_duplicate_name_rejected(self):
        Organization.objects.create(name="Nova Collective", slug="nova-collective")
        self.client.force_login(self.organizer)
        response = self.client.post(reverse("organizations:create"), {"name": "Nova Collective"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "already exists")

    def test_player_redirects_to_application_flow(self):
        self.client.force_login(self.player)
        response = self.client.get(reverse("organizations:create"))
        self.assertRedirects(response, reverse("accounts:organizer_apply"))


class OrganizationProfileTests(TestCase):
    """Profile editing incl. banner upload handling and verification toggle."""

    def setUp(self):
        self.client = Client()
        self.owner = User.objects.create_user(
            username="owner", email="o@example.com", password="StrongTestPass!123",
            role=User.Role.ORGANIZER,
        )
        self.admin = User.objects.create_user(
            username="admin", email="a@example.com", password="StrongTestPass!123",
            role=User.Role.ADMIN, is_staff=True,
        )
        self.org = Organization.objects.create(
            name="Ironclad", slug="ironclad", created_by=self.owner, region="MENA"
        )
        OrganizationMembership.objects.create(
            organization=self.org, user=self.owner, role=OrganizationMembership.OrgRole.OWNER
        )

    def test_owner_edits_profile_fields(self):
        self.client.force_login(self.owner)
        response = self.client.post(
            reverse("organizations:edit", args=["ironclad"]),
            {
                "name": "Ironclad",
                "region": "MENA & Asia",
                "tagline": "High-integrity brackets",
                "email": "ops@ironclad.test",
                "discord_handle": "ironclad",
            },
        )
        self.assertRedirects(response, reverse("organizations:edit", args=["ironclad"]))
        self.org.refresh_from_db()
        self.assertEqual(self.org.email, "ops@ironclad.test")

    def test_verification_toggle_admin_only(self):
        self.client.force_login(self.owner)
        response = self.client.post(reverse("organizations:verify", args=["ironclad"]))
        self.assertEqual(response.status_code, 403)
        self.org.refresh_from_db()
        self.assertFalse(self.org.is_verified)

        self.client.force_login(self.admin)
        self.client.post(reverse("organizations:verify", args=["ironclad"]))
        self.org.refresh_from_db()
        self.assertTrue(self.org.is_verified)
        self.assertEqual(self.org.approved_by_id, self.admin.pk)


class StaffInvitationTests(TestCase):
    """Invite, accept, decline, cancel, and duplicate protection."""

    def setUp(self):
        self.client = Client()
        self.owner = User.objects.create_user(
            username="owner", email="o@example.com", password="StrongTestPass!123",
            role=User.Role.ORGANIZER,
        )
        self.manager = User.objects.create_user(
            username="manager", email="m@example.com", password="StrongTestPass!123"
        )
        self.outsider = User.objects.create_user(
            username="outsider", email="x@example.com", password="StrongTestPass!123"
        )
        self.candidate = User.objects.create_user(
            username="candidate", email="c@example.com", password="StrongTestPass!123"
        )
        self.org = Organization.objects.create(name="Titan", slug="titan")
        OrganizationMembership.objects.create(
            organization=self.org, user=self.owner, role=OrganizationMembership.OrgRole.OWNER
        )
        OrganizationMembership.objects.create(
            organization=self.org, user=self.manager, role=OrganizationMembership.OrgRole.MANAGER
        )

    def _invite(self, user, username="candidate", role="member"):
        self.client.force_login(user)
        return self.client.post(
            reverse("organizations:invite", args=["titan"]),
            {"username": username, "role": role},
        )

    def test_owner_invites_manager_and_accept_creates_membership(self):
        self._invite(self.owner, role="manager")
        invitation = OrganizationInvitation.objects.get(
            organization=self.org, invitee=self.candidate
        )
        self.assertEqual(invitation.status, OrganizationInvitation.Status.PENDING)
        self.assertTrue(invitation.is_pending)

        self.client.force_login(self.candidate)
        response = self.client.post(
            reverse("organizations:invite_respond", args=[invitation.pk]),
            {"action": "accept"},
        )
        self.assertRedirects(response, reverse("organizations:my"))
        membership = OrganizationMembership.objects.get(organization=self.org, user=self.candidate)
        self.assertEqual(membership.role, OrganizationMembership.OrgRole.MANAGER)
        invitation.refresh_from_db()
        self.assertEqual(invitation.status, OrganizationInvitation.Status.ACCEPTED)

    def test_manager_cannot_invite_manager_role(self):
        self._invite(self.manager, role="manager")
        self.assertFalse(
            OrganizationInvitation.objects.filter(
                organization=self.org, invitee=self.candidate
            ).exists()
        )

    def test_duplicate_membership_and_pending_invitation_blocked(self):
        self._invite(self.owner)
        self._invite(self.owner)  # second pending invite for same user
        self.assertEqual(
            OrganizationInvitation.objects.filter(
                organization=self.org, invitee=self.candidate
            ).count(),
            1,
        )
        invitation = OrganizationInvitation.objects.get(
            organization=self.org, invitee=self.candidate
        )
        invitation.status = OrganizationInvitation.Status.DECLINED
        invitation.save(update_fields=["status"])
        self.client.force_login(self.candidate)
        response = self.client.post(
            reverse("organizations:invite_respond", args=[invitation.pk]),
            {"action": "accept"},
        )
        # Declined invitation can no longer be accepted
        self.assertFalse(
            OrganizationMembership.objects.filter(
                organization=self.org, user=self.candidate
            ).exists()
        )

    def test_only_invitee_can_respond(self):
        self._invite(self.owner)
        invitation = OrganizationInvitation.objects.get(
            organization=self.org, invitee=self.candidate
        )
        self.client.force_login(self.outsider)
        response = self.client.post(
            reverse("organizations:invite_respond", args=[invitation.pk]),
            {"action": "accept"},
        )
        self.assertEqual(response.status_code, 404)
