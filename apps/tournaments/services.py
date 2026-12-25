"""Tournament management services: creation, editing, publishing, groups, and registration."""

import logging

from django.core.exceptions import PermissionDenied, ValidationError
from django.utils import timezone

from apps.organizations.models import OrganizationMembership
from apps.registrations.models import Registration
from .models import Tournament, TournamentGroup, TournamentGroupHistory

logger = logging.getLogger("apps.tournaments")


def create_tournament(
    *,
    title,
    slug,
    game,
    organization,
    description="",
    format=Tournament.Format.SINGLE_ELIMINATION,
    team_size=None,
    max_teams,
    prize_pool="",
    entry_fee="",
    rules_text="",
    registration_deadline,
    start_date,
    end_date,
    captain,
    banner=None,
):
    """Create a new tournament. Only the organization's captain/manager can do this."""
    from apps.organizations.models import Organization

    # Verify organization membership
    if not OrganizationMembership.objects.filter(
        organization=organization, user=captain, role__in=OrganizationMembership.MANAGER_ROLES
    ).exists():
        raise PermissionDenied("Only organization managers can create tournaments.")

    # Derive team_size from game if not provided
    from apps.tournaments.models import GAME_SIZE_MAP
    game_slug = game.slug if hasattr(game, "slug") else str(game)
    if team_size is None:
        team_size = GAME_SIZE_MAP.get(game_slug, 5)

    tournament = Tournament(
        title=title,
        slug=slug,
        game_slug=game_slug,
        organization=organization,
        description=description,
        format=format,
        team_size=team_size,
        max_teams=max_teams,
        prize_pool=prize_pool,
        entry_fee=entry_fee,
        rules_text=rules_text,
        registration_deadline=registration_deadline,
        start_date=start_date,
        end_date=end_date,
        created_by=captain,
        banner=banner,
    )
    tournament.full_clean()
    tournament.save()
    logger.info("Tournament %s created by %s", tournament.pk, captain)
    return tournament


def publish_tournament(tournament, captain):
    """Transition a tournament from Draft to Open status."""
    if tournament.created_by_id != captain.pk and not _is_org_manager(captain, tournament.organization):
        raise PermissionDenied("Only the creator or organization managers can publish this tournament.")

    if tournament.status != Tournament.Status.DRAFT:
        raise ValidationError("Only draft tournaments can be published.")

    tournament.status = Tournament.Status.OPEN
    tournament.save(update_fields=["status"])
    logger.info("Tournament %s published by %s", tournament.pk, captain)
    return tournament


def cancel_tournament(tournament, captain):
    """Cancel a tournament. Only creator or org managers."""
    if tournament.created_by_id != captain.pk and not _is_org_manager(captain, tournament.organization):
        raise PermissionDenied("Only the creator or organization managers can cancel this tournament.")

    if tournament.status in (Tournament.Status.COMPLETED, Tournament.Status.CANCELLED):
        raise ValidationError("Cannot cancel a completed or already cancelled tournament.")

    tournament.status = Tournament.Status.CANCELLED
    tournament.save(update_fields=["status"])
    logger.info("Tournament %s cancelled by %s", tournament.pk, captain)
    return tournament


def archive_tournament(tournament, captain):
    """Archive a completed or cancelled tournament."""
    if tournament.created_by_id != captain.pk and not _is_org_manager(captain, tournament.organization):
        raise PermissionDenied("Only the creator or organization managers can archive this tournament.")

    if tournament.status != Tournament.Status.COMPLETED:
        raise ValidationError("Only completed tournaments can be archived.")

    tournament.status = Tournament.Status.COMPLETED
    tournament.save(update_fields=["status"])
    logger.info("Tournament %s archived by %s", tournament.pk, captain)
    return tournament


def assign_team_to_group(tournament, team, group, actor):
    """Manually assign a registered team to a specific group."""
    from apps.registrations.models import Registration

    # Verify team is registered for this tournament
    try:
        registration = Registration.objects.get(
            team=team,
            tournament=tournament.slug,
            status=Registration.Status.ACCEPTED,
        )
    except Registration.DoesNotExist:
        raise ValidationError(
            f"Team {team.name} is not registered for tournament {tournament.title}."
        )

    # Verify group belongs to tournament
    if group.tournament_id != tournament.pk:
        raise ValidationError("Group does not belong to this tournament.")

    # Check if team already assigned to a group
    if registration.group_id is not None:
        raise ValidationError(f"Team {team.name} is already assigned to group {registration.group.name}.")

    registration.group = group
    registration.save(update_fields=["group"])

    # Log history
    TournamentGroupHistory.objects.create(
        tournament=tournament,
        group=group,
        team=team,
        event_type=TournamentGroupHistory.EventType.TEAM_ASSIGNED,
        actor=actor,
        description=f"Team {team.name} assigned to {group.name}.",
    )

    return registration


def balance_assign_teams(tournament, actor):
    """Auto-assign all registered teams to groups using balanced distribution."""
    from apps.registrations.models import Registration

    # Get all accepted registrations for this tournament
    registrations = Registration.objects.filter(
        tournament=tournament.slug,
        status=Registration.Status.ACCEPTED,
    ).select_related("team", "team__captain")

    # Get or create groups
    groups = list(tournament.groups.all())
    if not groups:
        # Create default groups based on team count and max_teams per group
        cap = tournament.max_teams // 4 or 1  # at least 4 groups, or 1 if small
        num_groups = max(1, (registrations.count() + cap - 1) // cap)
        for i, name in enumerate([f"Group {chr(65 + i)}" for i in range(num_groups)]):
            group, _ = TournamentGroup.objects.get_or_create(
                tournament=tournament,
                name=name,
                defaults={
                    "max_teams": cap,
                    "assignment_method": Tournament.Group.AssignmentMethod.BALANCED,
                    "order": i + 1,
                },
            )
            groups.append(group)

    # Distribute evenly across groups
    for idx, registration in enumerate(registrations):
        group = groups[idx % len(groups)]
        registration.group = group
        registration.save(update_fields=["group"])
        TournamentGroupHistory.objects.create(
            tournament=tournament,
            group=group,
            team=registration.team,
            event_type=TournamentGroupHistory.EventType.TEAM_ASSIGNED,
            actor=actor,
            description=f"Team {registration.team.name} assigned to {group.name} (balanced assignment).",
        )

    logger.info(
        "Balanced assignment completed for tournament %s: %d teams into %d groups",
        tournament.pk,
        registrations.count(),
        len(groups),
    )
    return registrations


def _is_org_manager(user, organization):
    """Check if a user is a manager of the given organization."""
    from apps.organizations.models import OrganizationMembership

    return OrganizationMembership.objects.filter(
        organization=organization,
        user=user,
        role__in=OrganizationMembership.MANAGER_ROLES,
    ).exists()