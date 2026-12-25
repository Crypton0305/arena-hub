"""Signal handlers for automatic notification triggers."""

import logging

from django.db.models.signals import post_save
from django.dispatch import receiver

logger = logging.getLogger("apps.notifications.signals")


# ---------------------------------------------------------------------------
# Registration approval/rejection notifications
# ---------------------------------------------------------------------------


@receiver(post_save, sender="registrations.Registration")
def registration_status_changed(sender, instance, created, **kwargs):
    """Trigger notifications when registration is approved or rejected."""
    from apps.registrations.models import Registration  # noqa: F811
    from apps.tournaments.models import Tournament
    from apps.teams.models import Team
    from apps.organizations.models import OrganizationMembership

    if created:
        # New registration submitted - notify org staff
        tournament = instance.tournament
        # Notify all org managers
        org_managers = User.objects.filter(
            organizationmembership__organization=tournament.organization,
            organizationmembership__role__in=OrganizationMembership.MANAGER_ROLES,
        )

        for manager in org_managers:
            Notification.objects.create(
                recipient=manager,
                type="registration",
                title="New Team Registration",
                message=f"Team '{instance.team.name}' has submitted registration for tournament '{tournament.title}'.",
            )
    else:
        # Registration status updated (approved/rejected)
        if instance.is_accepted:
            # Notify the team captain
            Notification.objects.create(
                recipient=instance.team.captain,
                type="registration",
                title="Registration Approved",
                message=f"Your team '{instance.team.name}' has been approved for tournament '{instance.tournament.title}'.",
            )
        elif instance.is_pending:
            # Notify the team captain of pending status
            Notification.objects.create(
                recipient=instance.team.captain,
                type="registration",
                title="Registration Pending",
                message=f"Your team '{instance.team.name}' registration is pending review for tournament '{instance.tournament.title}'.",
            )


# ---------------------------------------------------------------------------
# Match result published notifications
# ---------------------------------------------------------------------------


@receiver(post_save, sender="matches.MatchResult")
def match_result_published(sender, instance, created, **kwargs):
    """Trigger notification when match results are published."""
    # Only notify when results are first created or recomputed
    tournament = instance.match.tournament

    # Notify both teams
    for team in [instance.match.team_a, instance.match.team_b]:
        Notification.objects.create(
            recipient=team.captain,
            type="result",
            title="Match Result Published",
            message=f"Match result published: {instance.match.tournament.title} - "
                    f"{instance.match.round_type} Match {instance.match.match_number}. "
                    f"{team.name} placement: {instance.get_placement_display()} "
                    f"({instance.computed_total_points} points).",
        )

    # Notify org staff
    from apps.organizations.models import OrganizationMembership
    org_managers = User.objects.filter(
        organizationmembership__organization=tournament.organization,
        organizationmembership__role__in=OrganizationMembership.MANAGER_ROLES,
    )

    for manager in org_managers:
        Notification.objects.create(
            recipient=manager,
            type="result",
            title="Match Results Published",
            message=f"Match results published for {tournament.title} - "
                    f"Match {instance.match.match_number}. "
                    f"Placement points: {instance.computed_placement_points}, "
                    f"Total points: {instance.computed_total_points}.",
        )


# ---------------------------------------------------------------------------
# Lobby credentials released notification
# ---------------------------------------------------------------------------


def notify_lobby_credentials_released(match, actor):
    """Send notification when lobby credentials become visible."""
    tournament = match.tournament

    # Notify both teams
    for team in [match.team_a, match.team_b]:
        Notification.objects.create(
            recipient=team.captain,
            type="lobby",
            title="Lobby Credentials Released",
            message=f"Lobby credentials for {tournament.title} match are now visible. "
                    f"URL: {match.lobby_url or 'N/A'}, Password: {match.lobby_password or 'N/A'}.",
        )

    # Notify org staff
    from apps.organizations.models import OrganizationMembership
    org_managers = User.objects.filter(
        organizationmembership__organization=tournament.organization,
        organizationmembership__role__in=OrganizationMembership.MANAGER_ROLES,
    )

    for manager in org_managers:
        Notification.objects.create(
            recipient=manager,
            type="lobby",
            title="Lobby Credentials Released",
            message=f"Lobby credentials released for {tournament.title} match {match.match_number}. "
                    f"Teams can now view connection details.",
        )


# ---------------------------------------------------------------------------
# Tournament announcement notifications
# ---------------------------------------------------------------------------


def notify_tournament_announcement(tournament, title, message, actor=None):
    """Send announcement notification to all tournament participants."""
    # Notify all registered teams
    from apps.registrations.models import Registration

    registrations = Registration.objects.filter(
        tournament=tournament,
        status=Registration.Status.ACCEPTED,
    ).select_related("team", "team__captain")

    for registration in registrations:
        Notification.objects.create(
            recipient=registration.team.captain,
            type="announcement",
            title=f"Tournament Announcement: {title}",
            message=message,
        )

    # Notify org staff
    from apps.organizations.models import OrganizationMembership
    org_managers = User.objects.filter(
        organizationmembership__organization=tournament.organization,
        organizationmembership__role__in=OrganizationMembership.MANAGER_ROLES,
    )

    for manager in org_managers:
        Notification.objects.create(
            recipient=manager,
            type="announcement",
            title=f"Tournament Announcement: {title}",
            message=message,
        )


# ---------------------------------------------------------------------------
# Team invitation notifications
# ---------------------------------------------------------------------------


def notify_team_invitation(invited_user, inviting_user, team, message):
    """Send notification when a user is invited to join a team."""
    from django.contrib.auth import get_user_model

    User = get_user_model()
    Notification.objects.create(
        recipient=invited_user,
        type="team_invite",
        title=f"Invitation to Join {team.name}",
        message=message,
    )