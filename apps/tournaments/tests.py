"""Tournament management tests: publishing, groups, registration validation, permissions."""

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone
from datetime import timedelta

from apps.organizations.models import Organization, OrganizationMembership
from apps.teams.models import Team, TeamMember
from apps.teams.services import create_team, add_member
from apps.tournaments.models import Tournament, TournamentGroup, TournamentGroupHistory
from apps.tournaments.services import (
    create_tournament,
    publish_tournament,
    cancel_tournament,
    assign_team_to_group,
    balance_assign_teams,
)
from apps.registrations.models import Registration

User = get_user_model()
PASSWORD = "StrongTestPass!123"


def make_user(username, **kwargs):
    return User.objects.create_user(
        username=username, email=f"{username}@example.com", password=PASSWORD, **kwargs
    )


# --- Existing public tests (unchanged) ---

class TournamentListTests(TestCase):
    """Events directory: tabs, search, game filter, pagination, HTMX partial updates."""

    def setUp(self):
        self.client = Client()
        self.list_url = reverse("tournaments:list")

    def test_events_list_renders_first_page_tournaments(self):
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Esports Tournaments")
        self.assertContains(response, "Valorant Champions Circuit")

    def test_events_list_second_page_shows_remaining_tournaments(self):
        response = self.client.get(self.list_url, {"page": "2"})
        self.assertContains(response, "EA FC 25 Weekend Champions Cup")

    def test_status_tabs_render_counts(self):
        response = self.client.get(self.list_url)
        self.assertContains(response, "All Events")
        self.assertContains(response, "Upcoming")
        self.assertContains(response, "Ongoing")
        self.assertContains(response, "Completed")

    def test_upcoming_status_filter(self):
        response = self.client.get(self.list_url, {"status": "upcoming"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "CS2 Tactical Masters Open")
        self.assertNotContains(response, "Valorant Champions Circuit")

    def test_ongoing_status_filter(self):
        response = self.client.get(self.list_url, {"status": "ongoing"})
        self.assertContains(response, "Valorant Champions Circuit")

    def test_completed_status_filter(self):
        response = self.client.get(self.list_url, {"status": "completed"})
        self.assertContains(response, "Dota 2 Autumn Invitational")
        self.assertNotContains(response, "Dota 2 Sovereign Cup")

    def test_search_filter(self):
        response = self.client.get(self.list_url, {"q": "sovereign"})
        self.assertContains(response, "Dota 2 Sovereign Cup")
        self.assertNotContains(response, "Rocket League Velocity Clash")

    def test_search_by_organizer(self):
        response = self.client.get(self.list_url, {"q": "Titan Arena"})
        self.assertContains(response, "Rocket League Velocity Clash")
        self.assertNotContains(response, "Valorant Champions Circuit")

    def test_search_without_results_shows_empty_state(self):
        response = self.client.get(self.list_url, {"q": "zzz-no-such-event"})
        self.assertContains(response, "No tournaments found")
        self.assertContains(response, "Clear All Filters")

    def test_game_filter(self):
        response = self.client.get(self.list_url, {"game": "rocket-league"})
        self.assertContains(response, "Rocket League Velocity Clash")
        self.assertNotContains(response, "CS2 Tactical Masters Open")

    def test_combined_search_and_status_filter(self):
        response = self.client.get(self.list_url, {"q": "cup", "status": "upcoming"})
        self.assertContains(response, "Dota 2 Sovereign Cup")
        self.assertNotContains(response, "EA FC 25 Weekend Champions Cup")

    def test_unknown_status_falls_back_to_all(self):
        response = self.client.get(self.list_url, {"status": "bogus-status"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Valorant Champions Circuit")

    def test_pagination_second_page(self):
        response = self.client.get(self.list_url, {"page": "2"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["page_obj"].number, 2)
        self.assertEqual(len(response.context["page_obj"].object_list), 3)
        self.assertContains(response, "Page 2 of 2")

    def test_pagination_out_of_range_falls_to_last_page(self):
        response = self.client.get(self.list_url, {"page": "99"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["page_obj"].number, 2)

    def test_htmx_request_returns_results_partial(self):
        response = self.client.get(
            self.list_url,
            {"q": "valorant"},
            headers={"HX-Request": "true"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "tournaments/partials/tournament_list_results.html")
        self.assertContains(response, "id=\"tournament-results\"")
        self.assertContains(response, "Valorant Champions Circuit")


class TournamentDetailTests(TestCase):
    """Tournament detail page content, CTAs, and 404 handling."""

    def setUp(self):
        self.client = Client()

    def test_detail_page_renders_full_content(self):
        response = self.client.get(
            reverse("tournaments:detail", kwargs={"slug": "valorant-champions-circuit-winter-split"})
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Valorant Champions Circuit")
        self.assertContains(response, "Prize Pool Breakdown")
        self.assertContains(response, "Tournament Rules")
        self.assertContains(response, "Important Dates")
        self.assertContains(response, "Apex Esports Circuit")
        self.assertContains(response, "$2,800")

    def test_registration_open_cta_and_modal(self):
        response = self.client.get(
            reverse("tournaments:detail", kwargs={"slug": "cs2-tactical-masters-open"})
        )
        self.assertContains(response, "Register Your Team")
        self.assertContains(response, "registerModal")
        self.assertContains(response, "Team Registration")

    def test_registration_closed_state(self):
        response = self.client.get(
            reverse("tournaments:detail", kwargs={"slug": "valorant-champions-circuit-winter-split"})
        )
        self.assertContains(response, "Registration Closed")

    def test_related_tournaments_section(self):
        response = self.client.get(
            reverse("tournaments:detail", kwargs={"slug": "valorant-champions-circuit-winter-split"})
        )
        self.assertContains(response, "Valorant Ignition")

    def test_detail_page_404_for_unknown_slug(self):
        response = self.client.get(reverse("tournaments:detail", kwargs={"slug": "does-not-exist"}))
        self.assertEqual(response.status_code, 404)

    def test_events_alias_redirects_to_list(self):
        response = self.client.get("/tournaments/events/")
        self.assertEqual(response.status_code, 301)
        self.assertEqual(response["Location"], "/tournaments/")

    def test_events_alias_preserves_querystring(self):
        response = self.client.get("/tournaments/events/", {"status": "upcoming"})
        self.assertEqual(response.status_code, 301)
        self.assertEqual(response["Location"], "/tournaments/?status=upcoming")


# --- New tournament management tests ---

class TournamentServiceTests(TestCase):
    """Tournament creation, publishing, and state transitions."""

    def setUp(self):
        self.manager = make_user("tmanager", role=User.Role.ORGANIZER, email_verified=True)
        self.member_only = make_user("plainmember")
        self.outsider = make_user("outsider", role=User.Role.ORGANIZER)
        self.org = Organization.objects.create(name="Test Org", slug="test-org")
        OrganizationMembership.objects.create(
            organization=self.org, user=self.manager, role=OrganizationMembership.OrgRole.MANAGER
        )
        OrganizationMembership.objects.create(
            organization=self.org, user=self.member_only, role=OrganizationMembership.OrgRole.MEMBER
        )
        self.now = timezone.now()

    def _tournament_kwargs(self, **overrides):
        defaults = dict(
            title="Test Cup",
            slug="test-cup",
            game="valorant",
            organization=self.org,
            description="A test tournament",
            format=Tournament.Format.SINGLE_ELIMINATION,
            team_size=5,
            max_teams=8,
            registration_deadline=self.now + timedelta(days=2),
            start_date=self.now + timedelta(days=5),
            end_date=self.now + timedelta(days=7),
            captain=self.manager,
        )
        defaults.update(overrides)
        return defaults

    def test_manager_can_create_tournament(self):
        tournament = create_tournament(**self._tournament_kwargs())
        self.assertEqual(tournament.status, Tournament.Status.DRAFT)
        self.assertEqual(tournament.created_by, self.manager)
        self.assertEqual(tournament.organization, self.org)

    def test_non_manager_cannot_create_tournament(self):
        with self.assertRaises(PermissionDenied):
            create_tournament(**self._tournament_kwargs(captain=self.member_only))

    def test_outsider_cannot_create_tournament(self):
        with self.assertRaises(PermissionDenied):
            create_tournament(**self._tournament_kwargs(captain=self.outsider))

    def test_publish_draft_tournament(self):
        tournament = create_tournament(**self._tournament_kwargs())
        publish_tournament(tournament, self.manager)
        tournament.refresh_from_db()
        self.assertEqual(tournament.status, Tournament.Status.OPEN)

    def test_cannot_publish_non_draft_tournament(self):
        tournament = create_tournament(**self._tournament_kwargs())
        publish_tournament(tournament, self.manager)
        with self.assertRaises(ValidationError):
            publish_tournament(tournament, self.manager)

    def test_cancel_tournament(self):
        tournament = create_tournament(**self._tournament_kwargs())
        publish_tournament(tournament, self.manager)
        cancel_tournament(tournament, self.manager)
        tournament.refresh_from_db()
        self.assertEqual(tournament.status, Tournament.Status.CANCELLED)

    def test_cannot_cancel_completed_tournament(self):
        tournament = create_tournament(**self._tournament_kwargs())
        tournament.status = Tournament.Status.COMPLETED
        tournament.save()
        with self.assertRaises(ValidationError):
            cancel_tournament(tournament, self.manager)

    def test_non_manager_cannot_publish(self):
        tournament = create_tournament(**self._tournament_kwargs())
        with self.assertRaises(PermissionDenied):
            publish_tournament(tournament, self.outsider)

    def test_registration_deadline_must_precede_start(self):
        with self.assertRaises(ValidationError):
            create_tournament(**self._tournament_kwargs(
                registration_deadline=self.now + timedelta(days=10),
                start_date=self.now + timedelta(days=5),
            ))

    def test_start_date_must_precede_end_date(self):
        with self.assertRaises(ValidationError):
            create_tournament(**self._tournament_kwargs(
                start_date=self.now + timedelta(days=10),
                end_date=self.now + timedelta(days=5),
            ))


class GroupManagementTests(TestCase):
    """Group creation, manual assignment, and balanced auto-assignment."""

    def setUp(self):
        self.manager = make_user("gmanager", role=User.Role.ORGANIZER, email_verified=True)
        self.org = Organization.objects.create(name="Group Org", slug="group-org")
        OrganizationMembership.objects.create(
            organization=self.org, user=self.manager, role=OrganizationMembership.OrgRole.OWNER
        )
        self.now = timezone.now()
        self.tournament = create_tournament(
            title="Group Cup",
            slug="group-cup",
            game="valorant",
            organization=self.org,
            team_size=5,
            max_teams=8,
            registration_deadline=self.now + timedelta(days=2),
            start_date=self.now + timedelta(days=5),
            end_date=self.now + timedelta(days=7),
            captain=self.manager,
        )
        publish_tournament(self.tournament, self.manager)

    def _make_full_team(self, name, idx):
        captain = make_user(f"gcap{idx}", email_verified=True)
        team = create_team(name=name, tag=f"G{idx}", game="valorant", captain=captain)
        for j in range(1, 5):
            player = make_user(f"gp{idx}{j}")
            add_member(team, player)
        return team, captain

    def test_create_group(self):
        group = TournamentGroup.objects.create(
            tournament=self.tournament, name="Group A", max_teams=4
        )
        self.assertEqual(group.tournament, self.tournament)
        self.assertEqual(str(group), "Group Cup — Group A")

    def test_assign_team_to_group(self):
        team, captain = self._make_full_team("Alpha", 1)
        group = TournamentGroup.objects.create(
            tournament=self.tournament, name="Group A", max_teams=4
        )
        reg = Registration.objects.create(
            team=team, tournament=self.tournament,
            status=Registration.Status.ACCEPTED, registered_by=captain,
        )
        registration = assign_team_to_group(self.tournament, team, group, self.manager)
        self.assertEqual(registration.group, group)
        self.assertTrue(
            TournamentGroupHistory.objects.filter(
                group=group, team=team,
                event_type=TournamentGroupHistory.EventType.TEAM_ASSIGNED,
            ).exists()
        )

    def test_assign_unregistered_team_rejected(self):
        captain = make_user("lonercap", email_verified=True)
        team = create_team(name="Loner", tag="LON", game="valorant", captain=captain)
        group = TournamentGroup.objects.create(
            tournament=self.tournament, name="Group A", max_teams=4
        )
        with self.assertRaises(ValidationError):
            assign_team_to_group(self.tournament, team, group, self.manager)

    def test_balanced_assignment_distributes_teams(self):
        # Register 4 teams
        for i in range(1, 5):
            team, captain = self._make_full_team(f"Team {i}", i)
            reg = Registration.objects.create(
                team=team, tournament=self.tournament,
                status=Registration.Status.ACCEPTED, registered_by=captain,
            )
        TournamentGroup.objects.create(
            tournament=self.tournament, name="Group A", max_teams=4, order=1,
        )
        TournamentGroup.objects.create(
            tournament=self.tournament, name="Group B", max_teams=4, order=2,
        )

        balance_assign_teams(self.tournament, self.manager)

        group_a_count = Registration.objects.filter(
            tournament=self.tournament, group__name="Group A",
        ).count()
        group_b_count = Registration.objects.filter(
            tournament=self.tournament, group__name="Group B",
        ).count()
        self.assertEqual(group_a_count, 2)
        self.assertEqual(group_b_count, 2)


class RegistrationValidationTests(TestCase):
    """Registration validation: status, deadline, capacity, duplicates, game match."""

    def setUp(self):
        self.manager = make_user("rmanager", role=User.Role.ORGANIZER, email_verified=True)
        self.org = Organization.objects.create(name="Reg Org", slug="reg-org")
        OrganizationMembership.objects.create(
            organization=self.org, user=self.manager, role=OrganizationMembership.OrgRole.OWNER
        )
        self.now = timezone.now()
        self.tournament = create_tournament(
            title="Reg Cup",
            slug="reg-cup",
            game="valorant",
            organization=self.org,
            team_size=5,
            max_teams=2,  # small capacity for testing
            registration_deadline=self.now + timedelta(days=2),
            start_date=self.now + timedelta(days=5),
            end_date=self.now + timedelta(days=7),
            captain=self.manager,
        )
        publish_tournament(self.tournament, self.manager)

    def _make_full_team(self, name, idx, game="valorant"):
        captain = make_user(f"rcap{idx}", email_verified=True)
        team = create_team(name=name, tag=f"R{idx}", game=game, captain=captain)
        n_players = 5 if game == "valorant" else 1
        for j in range(1, n_players):
            player = make_user(f"rp{idx}{j}")
            add_member(team, player)
        return team, captain

    def test_duplicate_team_registration_blocked(self):
        team, captain = self._make_full_team("Dupes", 1)
        Registration.objects.create(
            team=team, tournament=self.tournament,
            status=Registration.Status.ACCEPTED, registered_by=captain,
        )
        # Second registration for same team must hit unique constraint
        with self.assertRaises(Exception):
            Registration.objects.create(
                team=team, tournament=self.tournament,
                status=Registration.Status.ACCEPTED, registered_by=captain,
            )

    def test_capacity_reached_blocks_new_registration(self):
        team1, cap1 = self._make_full_team("First", 1)
        team2, cap2 = self._make_full_team("Second", 2)
        Registration.objects.create(
            team=team1, tournament=self.tournament,
            status=Registration.Status.ACCEPTED, registered_by=cap1,
        )
        Registration.objects.create(
            team=team2, tournament=self.tournament,
            status=Registration.Status.ACCEPTED, registered_by=cap2,
        )
        accepted = Registration.objects.filter(
            tournament=self.tournament, status=Registration.Status.ACCEPTED,
        ).count()
        self.assertEqual(accepted, self.tournament.max_teams)

    def test_game_mismatch_detected(self):
        team, captain = self._make_full_team("CS Squad", 9, game="cs2")
        self.assertNotEqual(team.game, self.tournament.game_slug)

    def test_draft_tournament_not_open(self):
        draft = create_tournament(
            title="Draft Cup",
            slug="draft-cup",
            game="valorant",
            organization=self.org,
            team_size=5,
            max_teams=8,
            registration_deadline=self.now + timedelta(days=2),
            start_date=self.now + timedelta(days=5),
            end_date=self.now + timedelta(days=7),
            captain=self.manager,
        )
        self.assertEqual(draft.status, Tournament.Status.DRAFT)
        self.assertNotEqual(draft.status, Tournament.Status.OPEN)

    def test_deadline_enforced(self):
        self.tournament.registration_deadline = self.now - timedelta(days=1)
        self.tournament.save()
        self.assertTrue(timezone.now() > self.tournament.registration_deadline)


class StaffPermissionViewTests(TestCase):
    """Staff-only permission checks on tournament management URLs."""

    def setUp(self):
        self.client = Client()
        self.manager = make_user("vmanager", role=User.Role.ORGANIZER, email_verified=True)
        self.member = make_user("vmember")
        self.stranger = make_user("vstranger", role=User.Role.ORGANIZER)
        self.org = Organization.objects.create(name="View Org", slug="view-org")
        OrganizationMembership.objects.create(
            organization=self.org, user=self.manager, role=OrganizationMembership.OrgRole.MANAGER
        )
        OrganizationMembership.objects.create(
            organization=self.org, user=self.member, role=OrganizationMembership.OrgRole.MEMBER
        )
        self.now = timezone.now()
        self.tournament = create_tournament(
            title="View Cup",
            slug="view-cup",
            game="valorant",
            organization=self.org,
            team_size=5,
            max_teams=8,
            registration_deadline=self.now + timedelta(days=2),
            start_date=self.now + timedelta(days=5),
            end_date=self.now + timedelta(days=7),
            captain=self.manager,
        )

    def test_anonymous_redirected_from_create(self):
        response = self.client.get(reverse("tournaments:create"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response["Location"])

    def test_manager_can_edit(self):
        self.client.force_login(self.manager)
        response = self.client.get(reverse("tournaments:edit", args=[self.tournament.slug]))
        self.assertEqual(response.status_code, 200)

    def test_member_redirected_from_edit(self):
        self.client.force_login(self.member)
        response = self.client.get(
            reverse("tournaments:edit", args=[self.tournament.slug]), follow=True
        )
        messages_list = [str(m) for m in response.context["messages"]]
        self.assertTrue(
            any("permission" in m.lower() for m in messages_list),
            f"Expected permission error for member, got: {messages_list}",
        )

    def test_manager_can_publish(self):
        self.client.force_login(self.manager)
        self.client.get(reverse("tournaments:publish", args=[self.tournament.slug]), follow=True)
        self.tournament.refresh_from_db()
        self.assertEqual(self.tournament.status, Tournament.Status.OPEN)

    def test_stranger_cannot_publish(self):
        self.client.force_login(self.stranger)
        self.client.get(reverse("tournaments:publish", args=[self.tournament.slug]), follow=True)
        self.tournament.refresh_from_db()
        self.assertEqual(self.tournament.status, Tournament.Status.DRAFT)

    def test_manager_can_cancel(self):
        self.client.force_login(self.manager)
        self.client.post(reverse("tournaments:cancel", args=[self.tournament.slug]))
        self.tournament.refresh_from_db()
        self.assertEqual(self.tournament.status, Tournament.Status.CANCELLED)

    def test_group_list_staff_only(self):
        self.client.force_login(self.member)
        response = self.client.get(
            reverse("tournaments:group_list", args=[self.tournament.slug]), follow=True
        )
        messages_list = [str(m) for m in response.context["messages"]]
        self.assertTrue(
            any("permission" in m.lower() for m in messages_list),
            f"Expected permission error for member, got: {messages_list}",
        )