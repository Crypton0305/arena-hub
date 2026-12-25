"""Match views for ArenaHub: scheduling, detail, results, and standings."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q, Sum, Count, When, Case, IntegerField, Prefetch, Max
from django.http import JsonResponse, HttpResponseRedirect
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone

from apps.matches.models import Match, MatchResult, TournamentStanding, TournamentGroupStanding
from apps.matches.services.scoring import (
    calculate_match_result, 
    get_standings, 
    DEFAULT_SCORING_CONFIG,
    apply_tie_breakers,
)
from apps.registrations.models import Registration
from apps.tournaments.models import Tournament, TournamentGroup
from apps.teams.models import Team


@login_required
def match_list(request, tournament_slug):
    """List all matches for a tournament."""
    tournament = get_object_or_404(Tournament, slug=tournament_slug)

    matches = Match.objects.filter(
        tournament=tournament
    ).select_related("team_a", "team_b", "group").prefetch_related(
        Prefetch("team_a__tournament_registrations", queryset=Registration.objects.filter(tournament=tournament)),
        Prefetch("team_b__tournament_registrations", queryset=Registration.objects.filter(tournament=tournament)),
    ).order(
        "tournament", "group", "round_number", "match_number"
    )

    # Check if user has permission to view match details
    can_view = True
    if not tournament.is_open and not request.user.is_staff:
        can_view = False

    context = {
        "tournament": tournament,
        "matches": matches,
        "can_view": can_view,
    }
    return render(request, "matches/match_list.html", context)


@login_required
def match_detail(request, tournament_slug, match_id):
    """Show match detail and result entry form."""
    from apps.tournaments.models import Tournament

    tournament = get_object_or_404(Tournament, slug=tournament_slug)
    match = get_object_or_404(Match, pk=match_id, tournament=tournament)

    # Check permissions: org staff, team captain, or team member when visibility enabled
    can_edit = False
    can_enter_result = False

    # Organizer/manager always has access
    from apps.organizations.models import OrganizationMembership
    is_org_manager = OrganizationMembership.objects.filter(
        organization=tournament.organization,
        user=request.user,
        role__in=OrganizationMembership.MANAGER_ROLES,
    ).exists()

    # Team captain or member access
    is_team_member = False
    is_team_captain = False
    if match.team_a == request.teams or match.team_b == request.teams:
        is_team_member = True
        # Check if user is captain of this team
        from apps.teams.models import Team
        try:
            team = Team.objects.get(pk=match.team_a.pk) if match.team_a == request.teams else Team.objects.get(pk=match.team_b.pk)
            is_team_captain = team.captain_id == request.user.pk
        except:
            pass

    if is_org_manager:
        can_edit = True
        can_enter_result = True
    elif is_team_member:
        # When visibility is enabled, team members can see/enter results
        can_edit = True
        can_enter_result = True

    # Get existing results for this match
    existing_results = MatchResult.objects.filter(match=match).select_related("team")

    if request.method == "POST":
        # Handle result entry
        team_id = request.POST.get("team_id")
        placement = request.POST.get("placement")
        kills = request.POST.get("kills", 0)
        penalty_points = request.POST.get("penalty_points", 0)
        bonus_points = request.POST.get("bonus_points", 0)

        if team_id and placement:
            team = get_object_or_404(
                request.teams.model, pk=team_id
            ) if hasattr(request, "teams") else get_object_or_404(
                type("Team", (), {"pk": team_id})(), pk=team_id
            )

            # Compute the score
            result = calculate_match_result(
                placement=int(placement),
                kills=int(kills) if kills else 0,
                penalty_points=int(penalty_points) if penalty_points else 0,
                bonus_points=int(bonus_points) if bonus_points else 0,
                config=DEFAULT_SCORING_CONFIG,
            )

            # Create or update the result
            mr, created = MatchResult.objects.get_or_create(
                match=match,
                team_id=team_id,
                defaults={
                    "placement": int(placement),
                    "kills": int(kills) if kills else 0,
                    "penalty_points": int(penalty_points) if penalty_points else 0,
                    "bonus_points": int(bonus_points) if bonus_points else 0,
                    "computed_placement_points": result["placement_points"],
                    "computed_total_points": result["total_points"],
                },
            )
            if not created:
                mr.placement = int(placement)
                mr.kills = int(kills) if kills else 0
                mr.penalty_points = int(penalty_points) if penalty_points else 0
                mr.bonus_points = int(bonus_points) if bonus_points else 0
                mr.computed_placement_points = result["placement_points"]
                mr.computed_total_points = result["total_points"]
                mr.save()

            messages.success(request, f"Result entered for {team.name}: {result['total_points']} points")
            return redirect(
                "matches:match_detail",
                tournament_slug=tournament_slug,
                match_id=match.id,
            )

    context = {
        "tournament": tournament,
        "match": match,
        "existing_results": existing_results,
        "can_edit": can_edit,
        "can_enter_result": can_enter_result,
        "default_config": DEFAULT_SCORING_CONFIG,
    }
    return render(request, "matches/match_detail.html", context)


@login_required
def standings_view(request, tournament_slug, group=None):
    """Display standings/leaderboard for a tournament, optionally within a group."""
    from apps.tournaments.models import Tournament

    tournament = get_object_or_404(Tournament, slug=tournament_slug)

    if group:
        # Group-specific standings
        from apps.matches.models import TournamentGroupStanding

        group_obj = get_object_or_404(
            tournament.groups.model, pk=group, tournament=tournament
        ) if hasattr(tournament.groups, "model") else get_object_or_404(
            TournamentGroup, pk=group, tournament=tournament
        )

        standings = get_standings(tournament, group=group_obj)

        # Apply tie-breakers
        from apps.matches.services.scoring import apply_tie_breakers
        sorted_standings = apply_tie_breakers(standings)

        # Get group info
        group_name = group_obj.name if hasattr(group_obj, "name") else f"Group {group}"

        context = {
            "tournament": tournament,
            "group": group_obj,
            "group_name": group_name,
            "standings": sorted_standings,
            "is_group_view": True,
        }
    else:
        # Overall tournament standings
        from apps.matches.models import TournamentStanding

        standings = get_standings(tournament)

        context = {
            "tournament": tournament,
            "standings": standings,
            "is_group_view": False,
        }

    return render(request, "matches/standings.html", context)


@login_required
def standings_htmx(request, tournament_slug, group=None):
    """HTMX endpoint for switching between Overall and Group tabs in standings."""
    from apps.tournaments.models import Tournament

    tournament = get_object_or_404(Tournament, slug=tournament_slug)

    if group:
        # Group-specific standings
        group_obj = get_object_or_404(
            TournamentGroup, pk=group, tournament=tournament
        )

        standings = get_standings(tournament, group=group_obj)

        # Apply tie-breakers
        from apps.matches.services.scoring import apply_tie_breakers
        sorted_standings = apply_tie_breakers(standings)

        template_name = "matches/_standings_group_partial.html"
    else:
        # Overall tournament standings
        standings = get_standings(tournament)

        template_name = "matches/_standings_overall_partial.html"

    context = {
        "tournament": tournament,
        "standings": sorted_standings if group else standings,
        "group": group_obj if group else None,
        "is_group_view": bool(group),
    }

    return render(request, template_name, context)


@login_required
def match_cancel(request, tournament_slug, match_id):
    """Cancel a scheduled match."""
    from apps.tournaments.models import Tournament

    tournament = get_object_or_404(Tournament, slug=tournament_slug)
    match = get_object_or_404(Match, pk=match_id, tournament=tournament)

    # Only org staff or the match scheduler can cancel
    from apps.organizations.models import OrganizationMembership
    is_org_manager = OrganizationMembership.objects.filter(
        organization=tournament.organization,
        user=request.user,
        role__in=OrganizationMembership.MANAGER_ROLES,
    ).exists()

    if not is_org_manager and match.created_by_id != request.user.pk:
        messages.error(request, "You don't have permission to cancel this match.")
        return redirect("matches:match_detail", tournament_slug=tournament_slug, match_id=match.id)

    if request.method == "POST":
        match.status = Match.Status.CANCELLED
        match.save(update_fields=["status"])
        messages.success(request, f"Match {match.match_number} cancelled.")
        return redirect("matches:match_detail", tournament_slug=tournament_slug, match_id=match.id)

    return render(request, "matches/match_cancel_confirm.html", {
        "tournament": tournament,
        "match": match,
    })