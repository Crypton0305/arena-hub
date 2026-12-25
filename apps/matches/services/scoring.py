"""Scoring engine for ArenaHub matches and standings."""

import logging
from django.utils import timezone

from django.db.models import Q

logger = logging.getLogger("apps.matches.services.scoring")

# Game-specific scoring configurations
# Source: Official esports scoring tables for each game

# PUBG Mobile esports scoring configuration
PUBG_MOBILE_CONFIG = {
    "placement": {
        1: 10,  # 1st place
        2: 6,   # 2nd place
        3: 5,   # 3rd place
        4: 4,   # 4th place
        5: 3,   # 5th place
        6: 2,   # 6th place
        7: 1,   # 7th place
        8: 1,   # 8th place
        # 9th-16th place: 0 points (not explicitly listed, defaults to 0)
    },
    "kill": 1,  # 1 point per kill
    "bonus": 0,  # default bonus points
    "penalty": 0,  # default penalty points
}

# PUBG PC scoring configuration (standard 100-player squads)
PUBG_PC_CONFIG = {
    "placement": {
        1: 15,   # 1st place
        2: 12,   # 2nd place
        3: 10,   # 3rd place
        4: 8,    # 4th place
        5: 6,    # 5th place
        6: 5,    # 6th place
        7: 4,    # 7th place
        8: 3,    # 8th place
        9: 2,    # 9th place
        10: 1,   # 10th place
        # 11th-25th place: 0 points (not explicitly listed, defaults to 0)
    },
    "kill": 1,  # 1 point per kill
    "bonus": 0,  # default bonus points
    "penalty": 0,  # default penalty points
}

# FreeFire scoring configuration (50-player squads)
FREEFIRE_CONFIG = {
    "placement": {
        1: 12,   # 1st place
        2: 10,   # 2nd place
        3: 8,    # 3rd place
        4: 6,    # 4th place
        5: 4,    # 5th place
        6: 3,    # 6th place
        7: 2,    # 7th place
        8: 1,    # 8th place
        # 9th-25th place: 0 points (not explicitly listed, defaults to 0)
    },
    "kill": 1,  # 1 point per kill
    "bonus": 0,  # default bonus points
    "penalty": 0,  # default penalty points
}

# Game configuration mapping
GAME_SCORING_CONFIGS = {
    "pubg_mobile": PUBG_MOBILE_CONFIG,
    "pubg_pc": PUBG_PC_CONFIG,
    "freefire": FREEFIRE_CONFIG,
}

# Default configuration (PUBG Mobile for backward compatibility)
DEFAULT_SCORING_CONFIG = PUBG_MOBILE_CONFIG

# Complete placement point tables for each game
# 9th+ places = 0 points (implicit by absence in dict)

PUBG_MOBILE_PLACEMENT_TABLE = {
    1: 10, 2: 6, 3: 5, 4: 4, 5: 3, 6: 2, 7: 1, 8: 1,
}

PUBG_PC_PLACEMENT_TABLE = {
    1: 15, 2: 12, 3: 10, 4: 8, 5: 6, 6: 5, 7: 4, 8: 3, 9: 2, 10: 1,
}

FREEFIRE_PLACEMENT_TABLE = {
    1: 12, 2: 10, 3: 8, 4: 6, 5: 4, 6: 3, 7: 2, 8: 1,
}

# Game placement table mapping
GAME_PLACEMENT_TABLES = {
    "pubg_mobile": PUBG_MOBILE_PLACEMENT_TABLE,
    "pubg_pc": PUBG_PC_PLACEMENT_TABLE,
    "freefire": FREEFIRE_PLACEMENT_TABLE,
}


def calculate_match_result(
    *,
    placement,
    kills,
    penalty_points=0,
    bonus_points=0,
    config=None,
    game_slug=None,
):
    """
    Calculate match result scoring.

    Computes: placement_points + kills + bonus_points - penalty_points

    Args:
        placement: Integer placement (1-25, depending on game)
        kills: Number of kills
        penalty_points: Penalty points to deduct
        bonus_points: Bonus points to add
        config: Scoring config dict. Uses game-specific config if None.
        game_slug: Game identifier ('pubg_mobile', 'pubg_pc', 'freefire') to use game-specific config

    Returns:
        dict with placement_points, kill_points, bonus_points, penalty_points, total_points
    """
    # Determine which configuration to use
    if game_slug and game_slug in GAME_SCORING_CONFIGS:
        config = GAME_SCORING_CONFIGS[game_slug]
    elif config is None:
        config = DEFAULT_SCORING_CONFIG
    # else: use provided config

    # Get placement points from game-specific table
    if game_slug and game_slug in GAME_PLACEMENT_TABLES:
        placement_points = GAME_PLACEMENT_TABLES[game_slug].get(placement, 0)
    else:
        # Fallback to config placement table
        placement_points = config["placement"].get(placement, 0)

    # Kill points (1 point per kill by default)
    kill_points = kills * config["kill"]

    # Bonus points
    bonus = bonus_points if bonus_points else config["bonus"]

    # Penalty points (always deducted)
    penalty = penalty_points if penalty_points else config["penalty"]

    total_points = placement_points + kill_points + bonus - penalty

    logger.debug(
        "calculate_match_result: game=%s, placement=%s, kills=%s, penalty=%s, bonus=%s -> total=%s",
        game_slug,
        placement,
        kills,
        penalty,
        bonus,
        total_points,
    )

    return {
        "placement_points": placement_points,
        "kill_points": kill_points,
        "bonus_points": bonus,
        "penalty_points": penalty,
        "total_points": total_points,
    }


def get_standings(tournament, group=None):
    """
    Get aggregated standings for a tournament or tournament group.

    Aggregates per-team stats from MatchResult objects:
    - total_points: sum of all match total points
    - total_placement_points: sum of all match placement points
    - total_kills: sum of all match kills
    - total_wins: count of matches where the team placed 1st

    Args:
        tournament: Tournament instance
        group: Optional TournamentGroup instance. If None, returns overall standings.

    Returns:
        QuerySet of TournamentStanding (if group=None) or TournamentGroupStanding instances
    """
    # Get game-specific config for this tournament
    game_slug = tournament.game_slug
    scoring_config = GAME_SCORING_CONFIGS.get(game_slug, DEFAULT_SCORING_CONFIG)
    from apps.matches.models import MatchResult, Match
    from apps.registrations.models import Registration

    if group:
        # Group-specific standings
        registrations = Registration.objects.filter(
            tournament=tournament,
            group=group,
            status=Registration.Status.ACCEPTED,
        ).select_related("team")

        # Get all match results for teams in this group
        team_ids = registrations.values_list("team_id", flat=True)

        results = MatchResult.objects.filter(
            match__tournament=tournament,
            team_id__in=team_ids,
        ).select_related("team", "match")

        # Aggregate per-team stats
        from django.db.models import Sum, Count, When, Case, IntegerField

        standings = (
            results.values("team")
            .annotate(
                total_points=Sum("computed_total_points"),
                total_placement_points=Sum("computed_placement_points"),
                total_kills=Sum("kills"),
                total_wins=Count(
                    Case(
                        When(placement=1, then=1),
                        output_field=IntegerField(),
                    )
                ),
                total_matches=Count("id"),
            )
            .order_by("-total_points")
        )

        # Build TournamentGroupStanding objects or return the queryset
        # For now, return the annotated queryset; the view can convert as needed
        return standings

    else:
        # Overall tournament standings (across all groups)
        registrations = Registration.objects.filter(
            tournament=tournament,
            status=Registration.Status.ACCEPTED,
        ).select_related("team", "group")

        team_ids = registrations.values_list("team_id", flat=True)

        results = MatchResult.objects.filter(
            match__tournament=tournament,
            team_id__in=team_ids,
        ).select_related("team", "match")

        # Aggregate per-team stats
        from django.db.models import Sum, Count, When, Case, IntegerField

        standings = (
            results.values("team")
            .annotate(
                total_points=Sum("computed_total_points"),
                total_placement_points=Sum("computed_placement_points"),
                total_kills=Sum("kills"),
                total_wins=Count(
                    Case(
                        When(placement=1, then=1),
                        output_field=IntegerField(),
                    )
                ),
                total_matches=Count("id"),
            )
            .order_by("-total_points")
        )

        # Re-assign positions based on final ranking
        from apps.matches.models import TournamentStanding

        # Delete existing standings and rebuild positions
        TournamentStanding.objects.filter(tournament=tournament).delete()

        # Get last match timestamps for tie-breaking
        from apps.matches.models import MatchResult
        
        # Get last match timestamp for each team
        last_match_times = {}
        for team_id in [entry["team"] for entry in standings]:
            last_result = MatchResult.objects.filter(
                team_id=team_id,
                match__tournament=tournament
            ).order_by("-match__started_at").first()
            last_match_times[team_id] = last_result.match.started_at if last_result else None

        for idx, entry in enumerate(standings, start=1):
            TournamentStanding.objects.create(
                tournament=tournament,
                team_id=entry["team"],
                position=idx,
                total_points=entry.get("total_points") or 0,
                total_placement_points=entry.get("total_placement_points") or 0,
                total_kills=entry.get("total_kills") or 0,
                total_wins=entry.get("total_wins") or 0,
                total_matches=entry.get("total_matches") or 0,
                last_match_at=last_match_times.get(entry["team"]),
            )

        # Return the newly created standings ordered by position
        return TournamentStanding.objects.filter(
            tournament=tournament
        ).select_related("team")


def apply_tie_breakers(standings_queryset, tie_breaker_levels=None):
    """
    Apply tie-breaker sorting to a standings queryset.

    Tie-breaker order (per requirements):
    1. total_points DESC
    2. total_wins/wwcd DESC
    3. total_placement_points DESC
    4. total_kills DESC
    5. best/most recent match placement ASC

    Args:
        standings_queryset: QuerySet of TournamentStanding or TournamentGroupStanding
        tie_breaker_levels: List of tie-breaker level names. Defaults to the full 5-level order.

    Returns:
        Sorted list of standings with tie-breakers applied
    """
    if tie_breaker_levels is None:
        tie_breaker_levels = [
            "total_points",       # desc (default Django ordering)
            "total_wins",         # desc
            "total_placement_points",  # desc
            "total_kills",        # desc
            "last_match_at",      # asc - most recent best placement
        ]

    # Build Python sorted key function
    # Django ORM can't easily do multi-level DESC/ASC mixed ordering in all cases,
    # so we pull the data and sort in Python for precise tie-breaking

    standings_list = list(standings_queryset)

    def tie_breaker_key(standing):
        """Generate a sort key for tie-breaking."""
        keys = []
        for level in tie_breaker_levels:
            if level == "total_points":
                keys.append(-standing.total_points)  # DESC
            elif level == "total_wins":
                keys.append(-standing.total_wins)  # DESC
            elif level == "total_placement_points":
                keys.append(-standing.total_placement_points)  # DESC
            elif level == "total_kills":
                keys.append(-standing.total_kills)  # DESC
            elif level == "last_match_at":
                keys.append(standing.last_match_at or timezone.now())  # ASC - nulls last
            elif level == "best_placement":  # best placement (lowest number)
                # Get best placement from individual match results
                from apps.matches.models import MatchResult
                best_placement = MatchResult.objects.filter(
                    team_id=standing.team_id,
                    match__tournament=tournament
                ).order_by('placement').first()
                keys.append(best_placement.placement if best_placement else float('inf'))  # ASC - best placement first
            else:
                keys.append(0)
        return tuple(keys)

    # Sort applying tie-breakers
    sorted_standings = sorted(standings_list, key=tie_breaker_key)

    # Assign final positions
    for idx, standing in enumerate(sorted_standings, start=1):
        standing.position = idx

    return sorted_standings