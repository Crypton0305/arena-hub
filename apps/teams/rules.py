"""Team rules: roster sizes, team types, conflicting assignments, eligibility.

Tournament registration (upcoming phase) must call
``check_registration_eligibility`` before accepting a team.
"""

from django.core.exceptions import ValidationError

# Required starting players per supported game. ``allow_multiple_teams``
# controls whether one player may belong to several active teams in the game.
GAME_RULES = {
    "valorant": {"roster_size": 5, "allow_multiple_teams": False},
    "cs2": {"roster_size": 5, "allow_multiple_teams": False},
    "dota-2": {"roster_size": 5, "allow_multiple_teams": False},
    "league-of-legends": {"roster_size": 5, "allow_multiple_teams": False},
    "ea-fc-25": {"roster_size": 1, "allow_multiple_teams": False},
    "rocket-league": {"roster_size": 3, "allow_multiple_teams": False},
}

# Roster sizes not matching a named type are reported as custom.
TEAM_TYPE_LABELS = {1: "Solo", 2: "Duo", 3: "Trio", 4: "Squad", 5: "Squad"}
MAX_ROSTER_LIMIT = 10


def get_game_rules(game_slug: str) -> dict:
    """Return roster rules for a game; unknown games are treated as solo."""
    return GAME_RULES.get(game_slug, {"roster_size": 1, "allow_multiple_teams": False})


def game_choices() -> list[tuple[str, str]]:
    from apps.core.preview_data import GAMES

    return [(game["slug"], game["name"]) for game in GAMES]


def team_type_label(max_players: int) -> str:
    """Human label for a roster size: Solo, Duo, Trio, Squad, or Custom."""
    return TEAM_TYPE_LABELS.get(max_players, "Custom")


def user_active_teams_in_game(user, game_slug: str):
    from apps.teams.models import Team

    return Team.objects.filter(is_active=True, game=game_slug, members__user=user).distinct()


def validate_team_membership(team, user, created: bool = False) -> None:
    """Raise ValidationError when `user` may not join `team`.

    Covers duplicate membership, inactive accounts, full rosters, and
    conflicting teams in the same game where the rules prohibit them.
    """
    from apps.teams.models import TeamMember

    if not user.is_active or user.is_suspended:
        raise ValidationError("This account is not active and cannot join a team.")

    if TeamMember.objects.filter(team=team, user=user).exists():
        raise ValidationError(f"{user} is already a member of this team.")

    if not created and team.active_members_count >= team.max_players:
        raise ValidationError("This team's roster is full.")

    rules = get_game_rules(team.game)
    conflicts = user_active_teams_in_game(user, team.game).exclude(pk=team.pk)
    if conflicts.exists() and not rules["allow_multiple_teams"]:
        raise ValidationError(
            f"{user} already belongs to another {team.get_game_display()} team, "
            "and this game allows only one team per player."
        )


def check_registration_eligibility(team) -> tuple[bool, list[str]]:
    """Return (eligible, reasons) for registering `team` in its game."""
    from apps.teams.models import TeamMember

    reasons = []
    if not team.is_active:
        reasons.append("This team is no longer active.")

    rules = get_game_rules(team.game)
    members = list(team.members.select_related("user"))
    active_count = sum(1 for m in members if m.user.is_active and not m.user.is_suspended)

    if active_count < rules["roster_size"]:
        reasons.append(
            f"{team.get_game_display()} requires at least {rules['roster_size']} "
            f"eligible player(s); this team has {active_count}."
        )
    if active_count > team.max_players:
        reasons.append(
            f"This team has {active_count} players but its roster limit is {team.max_players}."
        )

    if not any(m.user_id == team.captain_id for m in members):
        reasons.append("The team captain must be on the roster.")

    for member in members:
        if not member.user.is_active or member.user.is_suspended:
            reasons.append(f"{member.user} is inactive or suspended.")
            continue
        if not rules["allow_multiple_teams"]:
            if user_active_teams_in_game(member.user, team.game).exclude(pk=team.pk).exists():
                reasons.append(
                    f"{member.user} belongs to another {team.get_game_display()} team."
                )

    return not reasons, reasons
