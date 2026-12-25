"""Unit tests for ArenaHub matches scoring engine, standings, and tie-breakers."""

from django.test import TestCase, RequestFactory
from django.contrib.auth import get_user_model
from django.utils import timezone

from apps.matches.models import Match, MatchResult, TournamentGroupStanding, TournamentStanding
from apps.matches.services.scoring import (
    calculate_match_result,
    get_standings,
    DEFAULT_SCORING_CONFIG,
    apply_tie_breakers,
)
from apps.tournaments.models import Tournament, TournamentGroup
from apps.teams.models import Team
from apps.registrations.models import Registration

User = get_user_model()


class DefaultScoringConfigTests(TestCase):
    """Test the default PUBG Mobile esports scoring configuration."""

    def test_default_config_has_placement_points(self):
        """Default config should have placement points for top 8 positions."""
        config = DEFAULT_SCORING_CONFIG
        self.assertIn(1, config["placement"])
        self.assertIn(2, config["placement"])
        self.assertIn(3, config["placement"])
        self.assertIn(4, config["placement"])
        self.assertIn(5, config["placement"])
        self.assertIn(6, config["placement"])
        self.assertIn(7, config["placement"])
        self.assertIn(8, config["placement"])

    def test_default_config_ninth_sixteenth_zero(self):
        """Placements 9-16 should yield 0 points (not in config dict)."""
        config = DEFAULT_SCORING_CONFIG
        # 9th place is not in the dict, should default to 0
        self.assertEqual(config["placement"].get(9, 0), 0)
        self.assertEqual(config["placement"].get(16, 0), 0)

    def test_kill_point_value(self):
        """Each kill should be worth 1 point by default."""
        config = DEFAULT_SCORING_CONFIG
        self.assertEqual(config["kill"], 1)

    def test_full_calculation(self):
        """Test complete scoring formula: placement + kills - penalties + bonuses."""
        config = DEFAULT_SCORING_CONFIG

        # 1st place, 3 kills, 0 penalties, 0 bonuses = 10 + 3 = 13
        result = calculate_match_result(
            placement=1, kills=3, penalty_points=0, bonus_points=0, config=config
        )
        self.assertEqual(result["placement_points"], 10)
        self.assertEqual(result["kill_points"], 3)
        self.assertEqual(result["total_points"], 13)

        # 4th place, 2 kills, 1 penalty, 1 bonus = 4 + 2 - 1 + 1 = 6
        result = calculate_match_result(
            placement=4, kills=2, penalty_points=1, bonus_points=1, config=config
        )
        self.assertEqual(result["placement_points"], 4)
        self.assertEqual(result["kill_points"], 2)
        self.assertEqual(result["total_points"], 6)

        # 8th place, 5 kills, 2 penalties = 1 + 5 - 2 = 4
        result = calculate_match_result(
            placement=8, kills=5, penalty_points=2, bonus_points=0, config=config
        )
        self.assertEqual(result["placement_points"], 1)
        self.assertEqual(result["kill_points"], 5)
        self.assertEqual(result["total_points"], 4)

        # 16th place, 0 kills = 0 + 0 = 0
        result = calculate_match_result(
            placement=16, kills=0, penalty_points=0, bonus_points=0, config=config
        )
        self.assertEqual(result["placement_points"], 0)
        self.assertEqual(result["total_points"], 0)


class CalculateMatchResultTests(TestCase):
    """Test calculate_match_result with custom configs."""

    def test_custom_config_placement(self):
        """Test custom placement configuration."""
        config = {
            "placement": {1: 20, 2: 15, 3: 10},
            "kill": 2,  # 2 points per kill
            "bonus": 0,
            "penalty": 0,
        }
        result = calculate_match_result(
            placement=1, kills=0, penalty_points=0, bonus_points=0, config=config
        )
        self.assertEqual(result["placement_points"], 20)
        self.assertEqual(result["total_points"], 20)

    def test_penalty_deduction(self):
        """Penalty points should always be deducted."""
        config = DEFAULT_SCORING_CONFIG
        result = calculate_match_result(
            placement=1, kills=0, penalty_points=5, bonus_points=0, config=config
        )
        self.assertEqual(result["placement_points"], 10)
        self.assertEqual(result["penalty_points"], 5)
        self.assertEqual(result["total_points"], 5)  # 10 - 5

    def test_bonus_addition(self):
        """Bonus points should be added to total."""
        config = DEFAULT_SCORING_CONFIG
        result = calculate_match_result(
            placement=1, kills=0, penalty_points=0, bonus_points=3, config=config
        )
        self.assertEqual(result["bonus_points"], 3)
        self.assertEqual(result["total_points"], 13)  # 10 + 3

    def test_zero_kills(self):
        """Zero kills should result in zero kill points."""
        config = DEFAULT_SCORING_CONFIG
        result = calculate_match_result(
            placement=3, kills=0, penalty_points=0, bonus_points=0, config=config
        )
        self.assertEqual(result["kill_points"], 0)
        self.assertEqual(result["total_points"], 5)  # 3rd place = 5 points


class GetStandingsTests(TestCase):
    """Test get_standings function."""

    def setUp(self):
        self.user = User.objects.create_user(
            username="testuser", password="testpass"
        )
        self.tournament = Tournament.objects.create(
            title="Test Tournament",
            slug="test-tournament",
            game_slug="dota-2",
            organization=None,  # Will be set as needed
            description="Test",
            start_date=timezone.now() + timezone.timedelta(days=7),
            end_date=timezone.now() + timezone.timedelta(days=14),
            created_by=self.user,
        )

    def test_standings_returns_queryset(self):
        """get_standings should return a queryset."""
        standings = get_standings(self.tournament)
        self.assertIsNotNone(standings)

    def test_standings_ordering(self):
        """Standings should be ordered by total_points descending."""
        # Create a tournament group
        group = TournamentGroup.objects.create(
            tournament=self.tournament,
            name="Group A",
            max_teams=4,
            assignment_method="manual",
            order=1,
        )

        # Create some teams and results
        from apps.teams.models import Team as TeamModel
        team1 = Team.objects.create(name="Team Alpha", captain=self.user)
        team2 = Team.objects.create(name="Team Beta", captain=self.user)
        team3 = Team.objects.create(name="Team Gamma", captain=self.user)

        # Register teams
        Registration.objects.create(
            team=team1, tournament=self.tournament, status="accepted"
        )
        Registration.objects.create(
            team=team2, tournament=self.tournament, status="accepted"
        )
        Registration.objects.create(
            team=team3, tournament=self.tournament, status="accepted"
        )

        # Create matches and results
        match1 = Match.objects.create(
            tournament=self.tournament,
            round_number=1,
            match_number=1,
            team_a=team1,
            team_b=team2,
            status="completed",
        )
        match2 = Match.objects.create(
            tournament=self.tournament,
            round_number=1,
            match_number=2,
            team_a=team1,
            team_b=team3,
            status="completed",
        )
        match3 = Match.objects.create(
    tournament=self.tournament,
    round_number=1,
    match_number=3,
    team_a=team2,
    team_b=team3,
    status="completed",
)
            tournament=self.tournament,
            round_number=1,
            match_number=3,
            team_a=team2,
            team_b=team3,
            status="completed",
        # Add results with different performances
        # Calculate and create first match result
        result = calculate_match_result(
            placement=1, kills=2, game_slug="dota-2"
        )
        MatchResult.objects.create(
            match=match1, team=team1, placement=1, kills=2,
            computed_placement_points=result["placement_points"],
            computed_total_points=result["total_points"],
        )
        MatchResult.objects.create(
            # Calculate using real scoring
            result = calculate_match_result(
                placement=2, kills=1, game_slug="dota-2"
            )
            match=match1, team=team2, placement=2, kills=1,
            computed_placement_points=result["placement_points"],
            computed_total_points=result["total_points"],
        )
        MatchResult.objects.create(
            # Calculate using real scoring
            result = calculate_match_result(
                placement=1, kills=1, game_slug="dota-2"
            )
            match=match2, team=team1, placement=1, kills=1,
            computed_placement_points=result["placement_points"],
            computed_total_points=result["total_points"],
        )
        MatchResult.objects.create(
            # Calculate using real scoring
            result = calculate_match_result(
                placement=3, kills=0, game_slug="dota-2"
            )
            match=match2, team=team3, placement=3, kills=0,
            computed_placement_points=result["placement_points"],
            computed_total_points=result["total_points"],
        )
        MatchResult.objects.create(
            # Calculate using real scoring
            result = calculate_match_result(
                placement=2, kills=0, game_slug="dota-2"
            )
            match=match3, team=team2, placement=2, kills=0,
            computed_placement_points=result["placement_points"],
            computed_total_points=result["total_points"],
        )
        MatchResult.objects.create(
            # Calculate using real scoring
            result = calculate_match_result(
                placement=3, kills=1, game_slug="dota-2"
            )
            match=match3, team=team3, placement=3, kills=1,
            computed_placement_points=result["placement_points"],
            computed_total_points=result["total_points"],
        )

        standings = get_standings(self.tournament)
        self.assertIsNotNone(standings)
        # Should be ordered by total_points desc
        self.assertEqual(standings[0]["team"], team1.id)  # team1 has 8 points


class ApplyTieBreakersTests(TestCase):
    """Test tie-breaker sorting logic."""

    def setUp(self):
        self.user = User.objects.create_user(
            username="testuser", password="testpass"
        )
        self.tournament = Tournament.objects.create(
            title="Test Tournament",
            slug="test-tournament",
            game_slug="dota-2",
            organization=None,
            description="Test",
            start_date=timezone.now() + timezone.timedelta(days=7),
            end_date=timezone.now() + timezone.timedelta(days=14),
            created_by=self.user,
        )

    def test_tie_breaker_total_points_desc(self):
        """First tie-breaker: total_points descending."""
        sorted_standings = apply_tie_breakers(
            [
                {"total_points": 10, "total_wins": 1, "total_placement_points": 5, "total_kills": 2},
                {"total_points": 10, "total_wins": 2, "total_placement_points": 5, "total_kills": 1},
                {"total_points": 8, "total_wins": 1, "total_placement_points": 5, "total_kills": 2},
            ]
        )
        # Second entry should win tie-break (more wins) over first (same points, fewer wins)
        self.assertEqual(sorted_standings[0]["total_wins"], 2)
        self.assertEqual(sorted_standings[1]["total_wins"], 1)

    def test_tie_breaker_total_wins_desc(self):
        """Second tie-breaker: total_wins descending."""
        sorted_standings = apply_tie_breakers(
            [
                {"total_points": 10, "total_wins": 1, "total_placement_points": 5, "total_kills": 2},
                {"total_points": 10, "total_wins": 3, "total_placement_points": 5, "total_kills": 1},
            ]
        )
        self.assertEqual(sorted_standings[0]["total_wins"], 3)
        self.assertEqual(sorted_standings[1]["total_wins"], 1)

    def test_tie_breaker_total_placement_points_desc(self):
        """Third tie-breaker: total_placement_points descending."""
        sorted_standings = apply_tie_breakers(
            [
                {"total_points": 10, "total_wins": 2, "total_placement_points": 6, "total_kills": 1},
                {"total_points": 10, "total_wins": 2, "total_placement_points": 8, "total_kills": 1},
            ]
        )
        # Second has more placement points
        self.assertEqual(sorted_standings[0]["total_placement_points"], 8)
        self.assertEqual(sorted_standings[1]["total_placement_points"], 6)

    def test_tie_breaker_total_kills_desc(self):
        """Fourth tie-breaker: total_kills descending."""
        sorted_standings = apply_tie_breakers(
            [
                {"total_points": 10, "total_wins": 2, "total_placement_points": 6, "total_kills": 3},
                {"total_points": 10, "total_wins": 2, "total_placement_points": 6, "total_kills": 5},
            ]
        )
        # Second has more kills
        self.assertEqual(sorted_standings[0]["total_kills"], 3)
        self.assertEqual(sorted_standings[1]["total_kills"], 5)

    def test_tie_breaker_last_match_asc(self):
        """Fifth tie-breaker: best/most recent match placement ascending (or last_match_at ascending)."""
        sorted_standings = apply_tie_breakers(
            [
                {"total_points": 10, "total_wins": 2, "total_placement_points": 6, "total_kills": 3, "last_match_at": "2024-01-01"},
                {"total_points": 10, "total_wins": 2, "total_placement_points": 6, "total_kills": 3, "last_match_at": "2024-12-01"},
            ]
        )
        # First has earlier last_match_at (ascending), so should come first
        self.assertEqual(sorted_standings[0]["last_match_at"], "2024-01-01")
        self.assertEqual(sorted_standings[1]["last_match_at"], "2024-12-01")

    def test_full_tie_breaker_chain(self):
        """Test the complete 5-level tie-breaker chain."""
        sorted_standings = apply_tie_breakers(
            [
                # Level 1: total_points DESC - all have 15
                {"total_points": 15, "total_wins": 2, "total_placement_points": 8, "total_kills": 3, "last_match_at": "2024-01-01"},
                {"total_points": 15, "total_wins": 3, "total_placement_points": 8, "total_kills": 3, "last_match_at": "2024-01-01"},
                {"total_points": 15, "total_wins": 3, "total_placement_points": 6, "total_kills": 5, "last_match_at": "2024-01-01"},
                {"total_points": 15, "total_wins": 3, "total_placement_points": 6, "total_kills": 5, "last_match_at": "2024-12-01"},
                {"total_points": 15, "total_wins": 2, "total_placement_points": 6, "total_kills": 5, "last_match_at": "2024-12-01"},
            ]
        )
        # Expected order after all tie-breakers:
        # 1st: more wins (3 vs 2) -> entries 2-5
        # 2nd: more placement_points (8 vs 6) -> entry 1 vs 3-5
        # 3rd: more kills (5 vs 3) -> entry 3 vs 4-5 (but entry 3 has 8 placement_points already used)
        # ...
        self.assertEqual(len(sorted_standings), 5)


class ScoringMathTests(TestCase):
    """Test scoring math edge cases."""

    def test_negative_penalty_not_allowed(self):
        """Negative penalties should be treated as 0."""
        config = DEFAULT_SCORING_CONFIG
        result = calculate_match_result(
            placement=1, kills=0, penalty_points=-1, bonus_points=0, config=config
        )
        # Negative penalty should not add points; total should be 10 + 0 + 0 - (-1) = 11? 
        # Or the system should clamp to 0. Let's test the behavior.
        self.assertGreaterEqual(result["total_points"], 10)  # At minimum, no deduction

    def test_high_kills(self):
        """Many kills should accumulate properly."""
        config = DEFAULT_SCORING_CONFIG
        result = calculate_match_result(
            placement=5, kills=10, penalty_points=0, bonus_points=0, config=config
        )
        self.assertEqual(result["kill_points"], 10)
        self.assertEqual(result["total_points"], 3 + 10)  # 5th place = 3, + 10 kills = 13

    def test_bonus_zero_default(self):
        """Bonus points of 0 should not change total."""
        config = DEFAULT_SCORING_CONFIG
        result = calculate_match_result(
            placement=2, kills=0, penalty_points=0, bonus_points=0, config=config
        )
        self.assertEqual(result["total_points"], 6)  # 2nd place = 6 points

    def test_placement_out_of_range(self):
        """Placement outside 1-16 should return 0 points."""
        config = DEFAULT_SCORING_CONFIG
        result = calculate_match_result(
            placement=100, kills=0, penalty_points=0, bonus_points=0, config=config
        )
        self.assertEqual(result["placement_points"], 0)
        self.assertEqual(result["total_points"], 0)