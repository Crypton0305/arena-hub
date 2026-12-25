"""Views for ArenaHub analytics dashboard and CSV exports."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models import Count, Sum, Q
from django.http import JsonResponse, HttpResponse
from django.shortcuts import render, redirect
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from apps.organizations.models import OrganizationMembership
from apps.analytics.models import AuditLog, DashboardKPI
from apps.matches.models import Match, MatchResult
from apps.tournaments.models import Tournament
from apps.registrations.models import Registration


def _is_org_staff(user):
    """Check if user is organization staff/manager."""
    if not user.is_authenticated:
        return False
    if user.is_staff:
        return True
    # Check if user has org membership with manager role
    # This will be checked per-organization in the dashboard view
    return True  # Placeholder - detailed check per org


@login_required
@user_passes_test(lambda u: _is_org_staff(u), login_url="core:home")
def dashboard(request):
    """Organizer/staff dashboard with KPI charts and statistics."""
    from apps.organizations.models import Organization

    # Get organizations the user is associated with
    user_orgs = Organization.objects.filter(
        memberships__user=request.user,
        memberships__role__in=OrganizationMembership.MANAGER_ROLES,
    ).distinct()

    # Calculate KPIs for overall system (or specific org)
    now = timezone.now()
    today = now.date()

    # Dashboard KPI cards
    kpis = {
        "total_tournaments": Tournament.objects.count(),
        "pending_teams": Registration.objects.filter(
            status=Registration.Status.PENDING
        ).count(),
        "approved_teams": Registration.objects.filter(
            status=Registration.Status.ACCEPTED
        ).count(),
        "completed_matches": Match.objects.filter(
            status=Match.Status.COMPLETED
        ).count(),
        "upcoming_matches": Match.objects.filter(
            status=Match.Status.SCHEDULED
        ).count(),
        "total_kills": MatchResult.objects.aggregate(
            total=Sum("kills")
        )["total"] or 0,
    }

    # Chart data: registrations over time (last 30 days)
    from datetime import timedelta
    from django.db.models import DateField
    from django.db.models.functions import Coalesce, ExtractMonth

    # Simplified chart data - registrations per month
    registrations_data = (
        Registration.objects.filter(registered_at__isnull=False)
        .extra({"month": "date(registered_at)"})
        .values("month")
        .annotate(count=Count("id"))
        .order_by("month")[:12]
    )

    # Chart data: top teams by points
    top_teams_data = (
        MatchResult.objects.select_related("team", "match__tournament")
        .values("team__name", "team__tag")
        .annotate(
            total_points=Sum("computed_total_points"),
            total_kills=Sum("kills"),
        )
        .order_by("-total_points")[:10]
    )

    # Recent audit log entries
    recent_audit = AuditLog.objects.select_related("actor").order_by(
        "-timestamp")[:20]

    context = {
        "kpis": kpis,
        "registrations_data": list(registrations_data),
        "top_teams_data": list(top_teams_data),
        "recent_audit": recent_audit,
        "user_orgs": user_orgs,
        "today": today,
    }
    return render(request, "analytics/dashboard.html", context)


@login_required
@user_passes_test(lambda u: _is_org_staff(u), login_url="core:home")
def audit_log(request):
    """View audit log entries with filtering."""
    from apps.organizations.models import Organization

    # Get user's organizations
    user_orgs = Organization.objects.filter(
        memberships__user=request.user,
        memberships__role__in=OrganizationMembership.MANAGER_ROLES,
    ).distinct()

    # Build queryset
    audit_entries = AuditLog.objects.select_related("actor").order_by("-timestamp")

    # Filter by action type if specified
    action_filter = request.GET.get("action")
    if action_filter:
        audit_entries = audit_entries.filter(action=action_filter)

    # Filter by target type if specified
    target_filter = request.GET.get("target_type")
    if target_filter:
        audit_entries = audit_entries.filter(target_type=target_filter)

    # Filter by date range if specified
    start_date = request.GET.get("start_date")
    end_date = request.GET.get("end_date")
    if start_date:
        audit_entries = audit_entries.filter(timestamp__gte=start_date)
    if end_date:
        audit_entries = audit_entries.filter(timestamp__lte=end_date)

    context = {
        "audit_entries": audit_entries[:100],
        "user_orgs": user_orgs,
        "action_choices": AuditLog.ActionType.choices,
        "target_choices": AuditLog.TargetType.choices,
        "selected_action": action_filter,
        "selected_target": target_filter,
        "selected_start_date": start_date,
        "selected_end_date": end_date,
    }
    return render(request, "analytics/audit_log.html", context)


@login_required
@user_passes_test(lambda u: _is_org_staff(u), login_url="core:home")
def csv_export(request, export_type):
    """CSV export endpoint for registrations, match results, or standings."""
    from io import StringIO, TextIOWrapper
    import csv

    # Check permissions
    from apps.organizations.models import OrganizationMembership
    is_manager = OrganizationMembership.objects.filter(
        organization__isnull=False,
        user=request.user,
        role__in=OrganizationMembership.MANAGER_ROLES,
    ).exists()

    if not request.user.is_staff and not is_manager:
        messages.error(request, "You don't have permission to export CSV data.")
        return redirect("analytics:dashboard")

    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = (
        f'attachment; filename="arenahub_{export_type}_{timezone.now().strftime("%Y%m%d")}.csv"'
    )

    writer = csv.writer(response)

    if export_type == "registrations":
        writer.writerow([
            "ID", "Team Name", "Tag", "Tournament", "Status",
            "Registered At", "Reviewed At", "Group"
        ])
        registrations = Registration.objects.select_related(
            "team", "team__captain", "tournament", "group"
        ).order_by("-registered_at")
        for reg in registrations:
            writer.writerow([
                reg.pk,
                reg.team.name,
                reg.team.tag or "",
                reg.tournament.title,
                reg.get_status_display(),
                reg.registered_at,
                reg.reviewed_at or "",
                reg.group.name if reg.group else "",
            ])

    elif export_type == "match_results":
        writer.writerow([
            "ID", "Match", "Tournament", "Team", "Placement",
            "Kills", "Penalty Points", "Bonus Points",
            "Placement Points", "Total Points", "Recorded At"
        ])
        results = MatchResult.objects.select_related(
            "match", "match__tournament", "team"
        ).order_by("-recorded_at")
        for result in results:
            writer.writerow([
                result.pk,
                result.match.pk,
                result.match.tournament.title,
                result.team.name,
                result.get_placement_display(),
                result.kills,
                result.penalty_points,
                result.bonus_points,
                result.computed_placement_points,
                result.computed_total_points,
                result.recorded_at,
            ])

    elif export_type == "standings":
        from apps.analytics.models import TournamentStanding

        writer.writerow([
            "Position", "Team", "Tournament", "Group",
            "Total Points", "Placement Points", "Kills", "Wins", "Matches"
        ])
        # Get overall standings for all tournaments
        standings = TournamentStanding.objects.select_related(
            "team", "tournament", "group"
        ).order_by("position")
        for standing in standings:
            writer.writerow([
                standing.position,
                standing.team.name,
                standing.tournament.title,
                standing.group.name if standing.group else "Overall",
                standing.total_points,
                standing.total_placement_points,
                standing.total_kills,
                standing.total_wins,
                standing.total_matches,
            ])

    else:
        messages.error(request, f"Unknown export type: {export_type}")
        return redirect("analytics:dashboard")

    return response


@login_required
@user_passes_test(lambda u: _is_org_staff(u), login_url="core:home")
def kpi_refresh(request):
    """Refresh dashboard KPI data for the current day."""
    from django.utils import timezone

    today = timezone.now().date()

    # Get or create KPI record for today
    kpi, created = DashboardKPI.objects.get_or_create(date=today)

    # Calculate metrics
    kpi.total_tournaments = Tournament.objects.count()
    kpi.pending_registrations = Registration.objects.filter(
        status=Registration.Status.PENDING
    ).count()
    kpi.approved_registrations = Registration.objects.filter(
        status=Registration.Status.ACCEPTED
    ).count()
    kpi.completed_matches = Match.objects.filter(
        status=Match.Status.COMPLETED
    ).count()
    kpi.upcoming_matches = Match.objects.filter(
        status=Match.Status.SCHEDULED
    ).count()
    kpi.total_kills_logged = MatchResult.objects.aggregate(
        total=Sum("kills")
    )["total"] or 0
    kpi.total_registrations = Registration.objects.count()
    kpi.save()

    messages.success(request, "Dashboard KPIs refreshed successfully.")
    return JsonResponse({
        "status": "success",
        "kpi": {
            "total_tournaments": kpi.total_tournaments,
            "pending_registrations": kpi.pending_registrations,
            "approved_registrations": kpi.approved_registrations,
            "completed_matches": kpi.completed_matches,
            "upcoming_matches": kpi.upcoming_matches,
            "total_kills_logged": kpi.total_kills_logged,
        }
    })