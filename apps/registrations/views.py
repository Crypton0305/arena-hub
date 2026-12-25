"""Registration views for tournament registrations."""

import logging

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.core import preview_data
from apps.organizations.models import OrganizationMembership
from apps.teams import services as team_services
from apps.teams.rules import check_registration_eligibility, get_game_rules, team_type_label
from apps.registrations.models import Registration
from apps.tournaments.models import Tournament
from apps.teams.models import TeamMember

logger = logging.getLogger("apps.registrations")


@login_required
def register_team_view(request, slug):
    """Team captain registers their team for an open tournament."""
    tournament = get_object_or_404(Tournament, slug=slug)

    # Only open tournaments accept registrations
    if tournament.status != Tournament.Status.OPEN:
        messages.error(request, "Registration is not open for this tournament.")
        return redirect("tournaments:detail", slug=slug)

    # Check registration deadline
    from django.utils import timezone as tz
    if tz.now() > tournament.registration_deadline:
        messages.error(request, "Registration deadline has passed.")
        return redirect("tournaments:detail", slug=slug)

    # Find the user's team in the matching game
    from apps.teams.models import Team as TeamModel

    try:
        team = TeamModel.objects.get(
            is_active=True,
            game=tournament.game_slug,
            members__user=request.user,
            members__role=TeamMember.Role.CAPTAIN,
        )
    except TeamModel.DoesNotExist:
        messages.error(
            request, "You must be the captain of a team in this game to register."
        )
        return redirect("tournaments:detail", slug=slug)

    # Check eligibility using existing rules
    eligible, reasons = check_registration_eligibility(team)
    if not eligible:
        messages.error(request, "\n".join(reasons))
        return redirect("teams:detail", slug=team.slug)

    # Check capacity
    registered_count = Registration.objects.filter(
        tournament=tournament.pk, status=Registration.Status.ACCEPTED
    ).count()
    if registered_count >= tournament.max_teams:
        messages.error(
            request, f"This tournament has reached its maximum capacity of {tournament.max_teams} teams."
        )
        return redirect("teams:detail", slug=team.slug)

    # Check for duplicate registration
    if Registration.objects.filter(team=team, tournament=tournament.pk).exists():
        messages.error(request, "This team is already registered for this tournament.")
        return redirect("teams:detail", slug=team.slug)

    if request.method == "POST":
        try:
            reg = Registration.objects.create(
                team=team,
                tournament=tournament,
                status=Registration.Status.ACCEPTED,
                registered_by=request.user,
            )
            # Log history
            from .models import RegistrationHistory

            RegistrationHistory.objects.create(
                registration=reg,
                event_type=RegistrationHistory.EventType.SUBMITTED,
                actor=request.user,
                description=f"Team {team.name} submitted registration for {tournament.title}.",
            )
            messages.success(
                request, f"{team.name} has been registered for {tournament.title}!"
            )
            return redirect("registrations:registered", slug=slug)
        except ValidationError as exc:
            messages.error(request, _error_text(exc))

    context = {
        "page_title": f"Register {team.name} for {tournament.title} | ArenaHub",
        "team": team,
        "tournament": tournament,
        "game_rules": get_game_rules(team.game),
        "team_type_label": team_type_label(team.max_players),
    }
    return render(request, "registrations/register.html", context)


def _error_text(exc) -> str:
    """Readable message list from ValidationError."""
    return "; ".join(str(m) for m in exc.messages)


@login_required
def registered_view(request, slug):
    """Show confirmation after team registration."""
    tournament = get_object_or_404(Tournament, slug=slug)
    registrations = (
        Registration.objects.select_related("team", "team__captain", "group")
        .filter(tournament=tournament.pk, status=Registration.Status.ACCEPTED)
        .order_by("-registered_at")[:20]
    )
    return render(
        request,
        "registrations/registered.html",
        {"page_title": f"Registered — {tournament.title} | ArenaHub", "tournament": tournament, "registrations": registrations},
    )