"""Team services: every roster change goes through here and is logged."""

import logging

from django.core.exceptions import PermissionDenied, ValidationError
from django.utils import timezone

from apps.teams.models import (
    Team,
    TeamHistory,
    TeamInvitation,
    TeamMember,
    _clean_tag,
)
from apps.teams.rules import get_game_rules, validate_team_membership

logger = logging.getLogger("apps.teams")


def record_history(team, event_type: str, description: str, actor=None) -> None:
    TeamHistory.objects.create(
        team=team, event_type=event_type, description=description, actor=actor
    )


def create_team(*, name, tag, game, captain, organization=None, **fields) -> Team:
    """Create a team and make `captain` its first roster member."""
    rules = get_game_rules(game)
    tag = _clean_tag(tag)
    team = Team(
        name=name.strip(),
        tag=tag,
        slug="",  # replaced below once the name is known
        game=game,
        captain=captain,
        organization=organization,
        **fields,
    )
    if team.max_players is None:
        team.max_players = rules["roster_size"]
    if not rules["allow_multiple_teams"]:
        from apps.teams.rules import user_active_teams_in_game

        if user_active_teams_in_game(captain, game).exists():
            raise ValidationError(
                "You already belong to a team in this game, and it allows only one team per player."
            )
    team.full_clean(exclude=["slug"])
    from apps.teams.models import unique_team_slug

    team.slug = unique_team_slug(team.name)
    team.save()
    TeamMember.objects.create(team=team, user=captain, role=TeamMember.Role.CAPTAIN)
    record_history(team, TeamHistory.EventType.CREATED, f"Team founded by {captain}.", captain)
    return team


def update_team(team, actor, **changes) -> None:
    """Apply validated field changes and log an update event."""
    if "tag" in changes:
        changes["tag"] = _clean_tag(changes["tag"])
    for field, value in changes.items():
        setattr(team, field, value)
    team.full_clean()
    team.save()
    record_history(team, TeamHistory.EventType.UPDATED, "Team details updated.", actor)


def add_member(team, user, actor=None) -> TeamMember:
    """Add a player after validating membership rules."""
    validate_team_membership(team, user)
    member = TeamMember.objects.create(team=team, user=user)
    record_history(
        team, TeamHistory.EventType.MEMBER_JOINED, f"{user} joined the roster.", actor or user
    )
    return member


def remove_member(team, member, actor) -> None:
    """Remove a non-captain roster member."""
    if member.team_id != team.pk:
        raise ValidationError("That player is not on this team.")
    if member.user_id == team.captain_id:
        raise ValidationError(
            "The captain cannot be removed. Transfer captaincy first or disband the team."
        )
    user = member.user
    member.delete()
    record_history(
        team,
        TeamHistory.EventType.MEMBER_REMOVED
        if actor.pk != user.pk
        else TeamHistory.EventType.MEMBER_LEFT,
        f"{user} {'was removed from' if actor.pk != user.pk else 'left'} the roster.",
        actor,
    )


def transfer_captaincy(team, new_captain, actor) -> None:
    """Hand captaincy to an existing roster member; the old captain stays on the roster."""
    member = team.members.filter(user=new_captain).first()
    if member is None:
        raise ValidationError("Captaincy can only be transferred to a current team member.")
    old = team.captain
    team.members.filter(user=old).update(role=TeamMember.Role.MEMBER)
    member.role = TeamMember.Role.CAPTAIN
    member.save(update_fields=["role"])
    team.captain = new_captain
    team.save(update_fields=["captain", "updated_at"])
    record_history(
        team,
        TeamHistory.EventType.CAPTAIN_TRANSFERRED,
        f"Captaincy transferred from {old} to {new_captain}.",
        actor,
    )


def respond_invitation(invitation, user, accept: bool) -> bool:
    """Accept or decline a pending invitation. Returns True when the user joined."""
    if invitation.invitee_id != user.pk:
        raise PermissionDenied("This invitation was sent to another player.")
    if not invitation.is_pending:
        raise ValidationError("This invitation is no longer active.")
    if not accept:
        invitation.status = TeamInvitation.Status.DECLINED
        invitation.responded_at = timezone.now()
        invitation.save(update_fields=["status", "responded_at"])
        return False

    add_member(invitation.team, user, invitation.inviter)
    invitation.status = TeamInvitation.Status.ACCEPTED
    invitation.responded_at = timezone.now()
    invitation.save(update_fields=["status", "responded_at"])
    return True


def create_invitation(team, invitee, inviter, message: str = "") -> TeamInvitation:
    """Invite a player, validating the invitation and membership rules first."""
    if invitee.pk == team.captain_id or team.members.filter(user=invitee).exists():
        raise ValidationError(f"{invitee} is already on this team.")
    validate_team_membership(team, invitee)
    return TeamInvitation.objects.create(
        team=team, invitee=invitee, inviter=inviter, message=message[:300]
    )
