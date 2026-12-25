"""Tests for teams: creation, roster rules, invitations, captaincy, permissions."""

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import Client, TestCase
from django.urls import reverse

from apps.organizations.models import Organization, OrganizationMembership
from apps.teams.models import Team, TeamHistory, TeamInvitation, TeamMember
from apps.teams.rules import check_registration_eligibility
from apps.teams.services import add_member, create_team, transfer_captaincy

User = get_user_model()
PASSWORD = "StrongTestPass!123"


def make_user(username, **kwargs):
    return User.objects.create_user(
        username=username, email=f"{username}@example.com", password=PASSWORD, **kwargs
    )


class TeamRuleTests(TestCase):
    """Roster sizes, duplicate membership, and conflicting team assignments."""

    def setUp(self):
        self.captain = make_user("cap", email_verified=True)
        self.p2 = make_user("p2")
        self.p3 = make_user("p3")

    def test_team_types_supported(self):
        # Solo (1), trio (3), squad (4), and squad (5) rosters; distinct captains
        # because these games allow only one team per player.
        for size, game in [("1", "ea-fc-25"), ("3", "rocket-league"), ("4", "rocket-league"), ("5", "valorant")]:
            captain = make_user(f"cap{size}", email_verified=True)
            team = create_team(
                name=f"Type {size}", tag=f"T{size}", game=game, captain=captain,
                max_players=int(size),
            )
            self.assertEqual(TeamMember.objects.filter(team=team).count(), 1)

    def test_roster_below_game_minimum_rejected_for_duo_rocket_league(self):
        with self.assertRaises(ValidationError):
            create_team(name="Too Small", tag="TINY", game="rocket-league", captain=self.captain, max_players=2)

    def test_custom_roster_size_allowed_when_at_least_game_minimum(self):
        team = create_team(
            name="Custom Six", tag="SIX", game="valorant", captain=self.captain, max_players=6
        )
        self.assertEqual(team.team_type, "Custom")

    def test_roster_below_game_minimum_rejected(self):
        with self.assertRaises(ValidationError):
            create_team(name="Too Small", tag="TINY", game="valorant", captain=self.captain, max_players=2)

    def test_duplicate_membership_rejected(self):
        team = create_team(name="Dupes", tag="DUP", game="valorant", captain=self.captain)
        add_member(team, self.p2)
        with self.assertRaises(ValidationError):
            add_member(team, self.p2)

    def test_conflicting_team_assignment_rejected_for_same_game(self):
        team_a = create_team(name="Alpha", tag="ALP", game="valorant", captain=self.captain)
        team_b_captain = make_user("cap2", email_verified=True)
        team_b = create_team(name="Bravo", tag="BRV", game="valorant", captain=team_b_captain)
        add_member(team_a, self.p2)
        with self.assertRaises(ValidationError):
            add_member(team_b, self.p2)

    def test_eligibility_requires_captain_on_roster_and_full_minimum(self):
        team = create_team(name="Eligibles", tag="ELG", game="valorant", captain=self.captain)
        eligible, reasons = check_registration_eligibility(team)
        self.assertFalse(eligible)
        add_member(team, self.p2)
        add_member(team, self.p3)
        member4 = make_user("p4")
        member5 = make_user("p5")
        add_member(team, member4)
        add_member(team, member5)
        eligible, reasons = check_registration_eligibility(team)
        self.assertTrue(eligible, reasons)

    def test_suspended_player_breaks_eligibility(self):
        team = create_team(name="Clean", tag="CLN", game="ea-fc-25", captain=self.captain)
        self.captain.is_suspended = True
        self.captain.save(update_fields=["is_suspended"])
        eligible, reasons = check_registration_eligibility(team)
        self.assertFalse(eligible)


class TeamServiceTests(TestCase):
    """Captaincy transfer, removals, and history logging."""

    def setUp(self):
        self.captain = make_user("capt", email_verified=True)
        self.player = make_user("mate")
        self.team = create_team(name="Vanguard", tag="VG", game="cs2", captain=self.captain)

    def test_transfer_captaincy_updates_roster_roles_and_history(self):
        add_member(self.team, self.player)
        transfer_captaincy(self.team, self.player, self.captain)
        self.team.refresh_from_db()
        self.assertEqual(self.team.captain, self.player)
        self.assertEqual(
            TeamMember.objects.get(team=self.team, user=self.player).role,
            TeamMember.Role.CAPTAIN,
        )
        self.assertEqual(
            TeamMember.objects.get(team=self.team, user=self.captain).role,
            TeamMember.Role.MEMBER,
        )
        self.assertTrue(
            TeamHistory.objects.filter(
                team=self.team, event_type=TeamHistory.EventType.CAPTAIN_TRANSFERRED
            ).exists()
        )

    def test_captain_cannot_be_removed(self):
        member = TeamMember.objects.get(team=self.team, user=self.captain)
        with self.assertRaises(ValidationError):
            from apps.teams.services import remove_member

            remove_member(self.team, member, self.player)

    def test_member_left_is_logged(self):
        add_member(self.team, self.player)
        member = TeamMember.objects.get(team=self.team, user=self.player)
        from apps.teams.services import remove_member

        remove_member(self.team, member, self.player)
        self.assertFalse(TeamMember.objects.filter(pk=member.pk).exists())
        self.assertTrue(
            TeamHistory.objects.filter(
                team=self.team, event_type=TeamHistory.EventType.MEMBER_LEFT
            ).exists()
        )


class TeamPermissionTests(TestCase):
    """Captain-only management enforced server-side."""

    def setUp(self):
        self.client = Client()
        self.captain = make_user("cap1", email_verified=True)
        self.member = make_user("crew")
        self.stranger = make_user("out")
        self.admin = make_user("root", role=User.Role.ADMIN, is_staff=True)
        self.team = create_team(name="Iron Five", tag="IR5", game="valorant", captain=self.captain)
        add_member(self.team, self.member)

    def test_anonymous_redirected_from_edit(self):
        response = self.client.get(reverse("teams:edit", args=[self.team.slug]))
        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response["Location"])

    def test_member_and_stranger_get_403_on_edit(self):
        for user in (self.member, self.stranger):
            self.client.force_login(user)
            self.assertEqual(
                self.client.get(reverse("teams:edit", args=[self.team.slug])).status_code,
                403,
            )

    def test_captain_and_platform_admin_can_manage(self):
        for user in (self.captain, self.admin):
            self.client.force_login(user)
            self.assertEqual(
                self.client.get(reverse("teams:edit", args=[self.team.slug])).status_code,
                200,
            )

    def test_only_captain_can_invite(self):
        self.client.force_login(self.member)
        response = self.client.post(
            reverse("teams:invite", args=[self.team.slug]), {"username": "out"}
        )
        self.assertEqual(response.status_code, 403)


class TeamFlowTests(TestCase):
    """End-to-end invitation, response, leaving, and profile views."""

    def setUp(self):
        self.client = Client()
        self.captain = make_user("captainx", email_verified=True)
        self.invitee = make_user("invitee")
        self.other = make_user("other")
        self.team = create_team(name="Skyline", tag="SKY", game="rocket-league", captain=self.captain, max_players=3)

    def test_full_invite_accept_flow(self):
        self.client.force_login(self.captain)
        response = self.client.post(
            reverse("teams:invite", args=[self.team.slug]), {"username": "invitee"}
        )
        self.assertRedirects(response, reverse("teams:edit", args=[self.team.slug]))
        invitation = TeamInvitation.objects.get(team=self.team, invitee=self.invitee)
        self.assertTrue(invitation.is_pending)

        # Invitee sees and accepts the invitation
        self.client.force_login(self.invitee)
        self.assertContains(self.client.get(reverse("teams:my")), "Skyline")
        self.client.post(
            reverse("teams:invite_respond", args=[invitation.pk]), {"action": "accept"}
        )
        self.assertTrue(TeamMember.objects.filter(team=self.team, user=self.invitee).exists())
        invitation.refresh_from_db()
        self.assertEqual(invitation.status, TeamInvitation.Status.ACCEPTED)

    def test_decline_flow(self):
        self.client.force_login(self.captain)
        self.client.post(reverse("teams:invite", args=[self.team.slug]), {"username": "invitee"})
        invitation = TeamInvitation.objects.get(team=self.team, invitee=self.invitee)
        self.client.force_login(self.invitee)
        self.client.post(
            reverse("teams:invite_respond", args=[invitation.pk]), {"action": "decline"}
        )
        self.assertFalse(TeamMember.objects.filter(team=self.team, user=self.invitee).exists())

    def test_member_can_leave_but_not_captain(self):
        add_member(self.team, self.invitee)
        self.client.force_login(self.invitee)
        response = self.client.post(reverse("teams:leave", args=[self.team.slug]))
        self.assertRedirects(response, reverse("teams:my"))
        self.assertFalse(TeamMember.objects.filter(team=self.team, user=self.invitee).exists())

        self.client.force_login(self.captain)
        response = self.client.post(reverse("teams:leave", args=[self.team.slug]), follow=True)
        self.assertContains(response, "Captains cannot leave")

    def test_public_profile_shows_roster_and_eligibility(self):
        self.client.force_login(self.other)
        response = self.client.get(reverse("teams:detail", args=[self.team.slug]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Skyline")
        self.assertContains(response, "Tournament Readiness")

    def test_verified_email_required_to_create_team(self):
        self.invitee.email_verified = False
        self.invitee.save(update_fields=["email_verified"])
        self.client.force_login(self.invitee)
        # Server-side gate: GET and POST both redirect away from the form.
        response = self.client.get(reverse("teams:create"))
        self.assertRedirects(response, reverse("accounts:dashboard"))
        response = self.client.post(
            reverse("teams:create"),
            {"name": "Nope", "tag": "NP", "game": "valorant", "max_players": "5"},
        )
        self.assertRedirects(response, reverse("accounts:dashboard"))
        self.assertEqual(Team.objects.filter(name="Nope").count(), 0)

    def test_team_can_belong_to_organization_of_manager(self):
        org = Organization.objects.create(name="Linked Org", slug="linked-org")
        OrganizationMembership.objects.create(
            organization=org, user=self.captain, role=OrganizationMembership.OrgRole.MANAGER
        )
        self.client.force_login(self.captain)
        self.client.post(
            reverse("teams:create"),
            {
                "name": "Linked Team", "tag": "LKT", "game": "valorant",
                "max_players": "5", "organization": str(org.pk),
            },
        )
        team = Team.objects.get(name="Linked Team")
        self.assertEqual(team.organization, org)
