"""Tournament public and admin views: listing, detail, creation, editing, publishing, groups, and registration."""

import logging

from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from apps.core import preview_data
from apps.organizations.models import OrganizationMembership
from apps.teams.models import Team
from apps.registrations.models import Registration
from .models import Tournament, TournamentGroup
from .forms import TournamentCreateForm, TournamentEditForm, TournamentGroupForm
from .services import (
    create_tournament,
    publish_tournament,
    cancel_tournament,
    archive_tournament,
    assign_team_to_group,
    balance_assign_teams,
    _is_org_manager,
)

from django.views.generic import RedirectView

logger = logging.getLogger("apps.tournaments")


class EventsRedirectView(RedirectView):
    """Compatibility alias redirecting legacy `/events/` traffic to the canonical list."""

    permanent = True

    def get_redirect_url(self, *args, **kwargs):
        list_url = reverse("tournaments:list")
        query = self.request.GET.urlencode()
        return f"{list_url}?{query}" if query else list_url

# --- Public Views ---


def tournament_list(request):
    """Public tournament listing with search, game filter, status filter, and pagination."""
    tournaments = preview_data.get_tournaments()
    search = request.GET.get("q", "").strip()
    game_slug = request.GET.get("game", "")
    
    # Detect game from URL path if no query param provided
    if not game_slug:
        path = request.path.rstrip("/")
        game_map = {
            "/tournaments/pubg-mobile": "pubg_mobile",
            "/tournaments/pubg-pc": "pubg_pc",
            "/tournaments/freefire": "freefire",
        }
        for path_prefix, g in game_map.items():
            if path.startswith(path_prefix):
                game_slug = g
                break
    status = request.GET.get("status", "")

    # Apply filters
    if search:
        needle = search.lower()
        tournaments = [
            t for t in tournaments
            if needle in t["title"].lower()
            or needle in t["game_name"].lower()
            or needle in t["organizer_name"].lower()
        ]
    if game_slug:
        tournaments = [t for t in tournaments if t["game_slug"] == game_slug]
    if status and status in ("upcoming", "ongoing", "completed"):
        tournaments = [t for t in tournaments if t["status"] == status]

    # Status filter UI
    STATUS_FILTERS = ("all", "upcoming", "ongoing", "completed")
    status_counts = {
        "all": len(tournaments),
        "upcoming": len([t for t in tournaments if t["status"] == "upcoming"]),
        "ongoing": len([t for t in tournaments if t["status"] == "ongoing"]),
        "completed": len([t for t in tournaments if t["status"] == "completed"]),
    }

    # Game choices from preview data
    from apps.tournaments.models import GAME_SIZE_MAP
    games = preview_data.get_games()

    paginator = Paginator(tournaments, 9)  # 9 per page, matching original
    page_obj = paginator.get_page(request.GET.get("page"))

    context = {
        "page_title": "Events — Browse Esports Tournaments | ArenaHub",
        "page_obj": page_obj,
        "is_paginated": page_obj.has_other_pages(),
        "query_params": request.GET.dict(),
        "games": games,
        "active_status": status,
        "active_game": game_slug,
        "search_query": search,
        "status_counts": status_counts,
        "status_base_qs": f"q={search}&status={status}&game={game_slug}" if search or status or game_slug else "",
        "total_results": len(tournaments),
    }

    if request.htmx:
        return render(request, "tournaments/partials/tournament_list_results.html", context)
    return render(request, "tournaments/list.html", context)


def tournament_detail(request, slug):
    """Public tournament detail page with banner, rules, dates, organizer info, and registration CTA."""
    tournament = preview_data.get_tournament_by_slug(slug)
    if tournament is None:
        raise Http404(f"No tournament found matching slug {slug!r}.")

    # Get related tournaments for the same game
    related = [
        t
        for t in preview_data.get_tournaments_for_game(tournament["game_slug"])
        if t["slug"] != slug
    ][:3]

    # Check if user can register
    can_register = False
    if request.user.is_authenticated:
        # Check if user has a team in the tournament's game
        from apps.teams.models import Team as TeamModel
        user_teams = TeamModel.objects.filter(
            is_active=True, game=tournament["game_slug"], members__user=request.user
        ).distinct()
        if user_teams.exists():
            can_register = True

    context = {
        "page_title": f"{tournament['title']} | ArenaHub",
        "tournament": tournament,
        "related_tournaments": related,
        "can_register": can_register,
        "registration_status": tournament.get("registration_status", "closed"),
    }
    return render(request, "tournaments/detail.html", context)


# --- Organization/Staff Views ---


@login_required
def tournament_create(request):
    """Tournament creation page for organization staff."""
    # Populate form choices
    from apps.games.models import Game  # assume games app exists with Game model
    # For now, use preview data games
    from apps.core.preview_data import GAMES
    game_choices = [(g["slug"], g["name"]) for g in GAMES]
    # Organizations - only those where user is manager or above
    from apps.organizations.models import Organization
    try:
        org_memberships = OrganizationMembership.objects.filter(
            user=request.user, role__in=OrganizationMembership.MANAGER_ROLES
        ).values_list("organization_id", "organization__name")
        org_choices = [(oid, oname) for oid, oname in org_memberships]
    except Exception:
        org_choices = []

    if request.method == "POST":
        form = TournamentCreateForm(request.POST)
        form.fields["game"].choices = game_choices
        form.fields["organization"].choices = org_choices

        if form.is_valid():
            try:
                game_slug = form.cleaned_data["game"]
                # Look up game from preview data
                game_dict = next((g for g in GAMES if g["slug"] == game_slug), None)
                if not game_dict:
                    messages.error(request, "Invalid game selection.")
                    return redirect("tournaments:create")

                # Resolve the organization object from the selected id
                organization = Organization.objects.filter(
                    pk=form.cleaned_data["organization"],
                    memberships__user=request.user,
                    memberships__role__in=OrganizationMembership.MANAGER_ROLES,
                ).first()
                if organization is None:
                    messages.error(request, "You can only create tournaments for organizations you manage.")
                    return redirect("tournaments:create")

                tournament = create_tournament(
                    title=form.cleaned_data["title"],
                    slug=form.cleaned_data["slug"],
                    game=game_slug,
                    organization=organization,
                    description=form.cleaned_data["description"],
                    format=form.cleaned_data["format"],
                    team_size=form.cleaned_data["team_size"],
                    max_teams=form.cleaned_data["max_teams"],
                    prize_pool=form.cleaned_data["prize_pool"],
                    entry_fee=form.cleaned_data["entry_fee"],
                    rules_text=form.cleaned_data["rules_text"],
                    registration_deadline=form.cleaned_data["registration_deadline"],
                    start_date=form.cleaned_data["start_date"],
                    end_date=form.cleaned_data["end_date"],
                    captain=request.user,
                    banner=request.FILES.get("banner"),
                )
                messages.success(request, f"Tournament '{tournament.title}' created successfully.")
                return redirect("tournaments:detail", slug=tournament.slug)
            except PermissionDenied as exc:
                messages.error(request, str(exc))
            except ValidationError as exc:
                messages.error(request, str(exc))
        else:
            messages.error(request, "Please correct the highlighted fields.")
    else:
        form = TournamentCreateForm()
        form.fields["game"].choices = game_choices
        form.fields["organization"].choices = org_choices

    context = {
        "page_title": "Create Tournament | ArenaHub",
        "form": form,
        "is_create": True,
    }
    return render(request, "tournaments/form.html", context)


@login_required
def tournament_edit(request, slug):
    """Edit tournament details - organizer or captain only."""
    tournament = get_object_or_404(Tournament, slug=slug)

    # Permission check: creator or org manager
    if tournament.created_by_id != request.user.pk and not _is_org_manager(request.user, tournament.organization):
        messages.error(request, "You don't have permission to edit this tournament.")
        return redirect("tournaments:detail", slug=slug)

    if request.method == "POST":
        form = TournamentEditForm(request.POST, instance=tournament)
        if form.is_valid():
            try:
                form.save()
                messages.success(request, "Tournament updated successfully.")
                return redirect("tournaments:detail", slug=slug)
            except ValidationError as exc:
                messages.error(request, str(exc))
    else:
        form = TournamentEditForm(instance=tournament)

    context = {
        "page_title": f"Edit {tournament.title} | ArenaHub",
        "form": form,
        "tournament": tournament,
    }
    return render(request, "tournaments/form.html", context)


@login_required
def tournament_publish(request, slug):
    """Publish a draft tournament (open for registration)."""
    tournament = get_object_or_404(Tournament, slug=slug)

    if tournament.created_by_id != request.user.pk and not _is_org_manager(request.user, tournament.organization):
        messages.error(request, "Only the creator or organization managers can publish this tournament.")
        return redirect("tournaments:detail", slug=slug)

    if tournament.status != Tournament.Status.DRAFT:
        messages.error(request, "Only draft tournaments can be published.")
        return redirect("tournaments:detail", slug=slug)

    try:
        publish_tournament(tournament, request.user)
        messages.success(request, f"Tournament '{tournament.title}' is now open for registration!")
    except ValidationError as exc:
        messages.error(request, str(exc))

    return redirect("tournaments:detail", slug=slug)


@login_required
def tournament_cancel(request, slug):
    """Cancel a tournament."""
    tournament = get_object_or_404(Tournament, slug=slug)

    if tournament.created_by_id != request.user.pk and not _is_org_manager(request.user, tournament.organization):
        messages.error(request, "Only the creator or organization managers can cancel this tournament.")
        return redirect("tournaments:detail", slug=slug)

    if tournament.status in (Tournament.Status.COMPLETED, Tournament.Status.CANCELLED):
        messages.error(request, "Cannot cancel a completed or already cancelled tournament.")
        return redirect("tournaments:detail", slug=slug)

    if request.method == "POST":
        try:
            cancel_tournament(tournament, request.user)
            messages.success(request, f"Tournament '{tournament.title}' has been cancelled.")
        except ValidationError as exc:
            messages.error(request, str(exc))
        return redirect("tournaments:detail", slug=slug)

    context = {
        "page_title": f"Cancel {tournament.title} | ArenaHub",
        "tournament": tournament,
    }
    return render(request, "tournaments/confirm_cancel.html", context)


@login_required
def tournament_archive(request, slug):
    """Archive a completed tournament."""
    tournament = get_object_or_404(Tournament, slug=slug)

    if tournament.created_by_id != request.user.pk and not _is_org_manager(request.user, tournament.organization):
        messages.error(request, "Only the creator or organization managers can archive this tournament.")
        return redirect("tournaments:detail", slug=slug)

    if tournament.status != Tournament.Status.COMPLETED:
        messages.error(request, "Only completed tournaments can be archived.")
        return redirect("tournaments:detail", slug=slug)

    if request.method == "POST":
        try:
            archive_tournament(tournament, request.user)
            messages.success(request, f"Tournament '{tournament.title}' has been archived.")
        except ValidationError as exc:
            messages.error(request, str(exc))
        return redirect("tournaments:detail", slug=slug)

    context = {
        "page_title": f"Archive {tournament.title} | ArenaHub",
        "tournament": tournament,
    }
    return render(request, "tournaments/confirm_archive.html", context)


@login_required
def group_list(request, slug):
    """List groups for a tournament (staff only)."""
    tournament = get_object_or_404(Tournament, slug=slug)

    if tournament.created_by_id != request.user.pk and not _is_org_manager(request.user, tournament.organization):
        messages.error(request, "You don't have permission to view this tournament's groups.")
        return redirect("tournaments:detail", slug=slug)

    groups = tournament.groups.all().order_by("order", "name")
    context = {
        "page_title": f"Groups — {tournament.title} | ArenaHub",
        "tournament": tournament,
        "groups": groups,
    }
    return render(request, "tournaments/group_list.html", context)


@login_required
def group_create(request, slug):
    """Create a new group for a tournament."""
    tournament = get_object_or_404(Tournament, slug=slug)

    if tournament.created_by_id != request.user.pk and not _is_org_manager(request.user, tournament.organization):
        messages.error(request, "Only tournament creators or org managers can create groups.")
        return redirect("tournaments:detail", slug=slug)

    if request.method == "POST":
        form = TournamentGroupForm(request.POST)
        if form.is_valid():
            # Check if group name already exists for this tournament
            name = form.cleaned_data["name"]
            if tournament.groups.filter(name=name).exists():
                form.add_error("name", "A group with this name already exists.")
            else:
                group = form.save(commit=False)
                group.tournament = tournament
                # Assign order based on existing groups
                last_order = tournament.groups.aggregate(models.Max("order"))["order__max"] or 0
                group.order = last_order + 1
                group.save()
                messages.success(request, f"Group '{group.name}' created successfully.")
                return redirect("tournaments:group_list", slug=slug)
    else:
        form = TournamentGroupForm(initial={"order": tournament.groups.count() + 1})

    context = {
        "page_title": f"Create Group — {tournament.title} | ArenaHub",
        "form": form,
        "tournament": tournament,
    }
    return render(request, "tournaments/group_form.html", context)


@login_required
@require_POST
def group_assign_team(request, slug, group_id):
    """Manually assign a team to a group."""
    tournament = get_object_or_404(Tournament, slug=slug)
    group = get_object_or_404(TournamentGroup, pk=group_id, tournament=tournament)

    if tournament.created_by_id != request.user.pk and not _is_org_manager(request.user, tournament.organization):
        messages.error(request, "You don't have permission to assign teams to groups.")
        return redirect("tournaments:detail", slug=slug)

    # Get teams that are registered but unassigned
    from apps.registrations.models import Registration

    unassigned = Registration.objects.filter(
        tournament=tournament.slug,
        status=Registration.Status.ACCEPTED,
        group__isnull=True,
    ).select_related("team")

    if not unassigned.exists():
        messages.info(request, "No unregistered teams available for assignment.")
        return redirect("tournaments:group_list", slug=slug)

    # Use first unassigned team (in a real UI, we'd let the staff choose)
    registration = unassigned.first()
    try:
        assign_team_to_group(tournament, registration.team, group, request.user)
        messages.success(request, f"Team {registration.team.name} assigned to group {group.name}.")
    except ValidationError as exc:
        messages.error(request, str(exc))

    return redirect("tournaments:group_list", slug=slug)


@login_required
@require_POST
def group_balance_assign(request, slug):
    """Balanced auto-assign all teams to groups."""
    tournament = get_object_or_404(Tournament, slug=slug)

    if tournament.created_by_id != request.user.pk and not _is_org_manager(request.user, tournament.organization):
        messages.error(request, "Only tournament creators or org managers can assign teams to groups.")
        return redirect("tournaments:detail", slug=slug)

    try:
        balance_assign_teams(tournament, request.user)
        messages.success(request, f"Teams balanced across groups for {tournament.title}.")
    except Exception as exc:
        messages.error(request, f"Assignment failed: {exc}")

    return redirect("tournaments:group_list", slug=slug)


@login_required
def team_register(request, slug):
    """Team captain registers their team for an open tournament."""
    tournament = get_object_or_404(Tournament, slug=slug)

    if tournament.status != Tournament.Status.OPEN:
        messages.error(request, "Registration is not open for this tournament.")
        return redirect("tournaments:detail", slug=slug)

    # Check registration deadline
    from django.utils import timezone as tz
    if tz.now() > tournament.registration_deadline:
        messages.error(request, "Registration deadline has passed.")
        return redirect("tournaments:detail", slug=slug)

    # Find the user's team in the matching game
    from apps.teams.models import Team as TeamModel, TeamMember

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
    from apps.teams.rules import check_registration_eligibility

    eligible, reasons = check_registration_eligibility(team)
    if not eligible:
        messages.error(request, "\n".join(reasons))
        return redirect("teams:detail", slug=team.slug)

    # Check capacity
    registered_count = Registration.objects.filter(
        tournament=tournament.slug,
        status=Registration.Status.ACCEPTED,
    ).count()
    if registered_count >= tournament.max_teams:
        messages.error(
            request, f"This tournament has reached its maximum capacity of {tournament.max_teams} teams."
        )
        return redirect("tournaments:detail", slug=team.slug)

    # Create registration
    from apps.registrations.models import Registration as RegModel

    # Check for duplicate
    if RegModel.objects.filter(team=team, tournament=tournament.slug).exists():
        messages.error(request, "This team is already registered for this tournament.")
        return redirect("teams:detail", slug=team.slug)

    registration = RegModel.objects.create(
        team=team,
        tournament=tournament.slug,
        status=RegModel.Status.ACCEPTED,
        registered_by=request.user,
    )

    messages.success(request, f"{team.name} has been registered for {tournament.title}!")
    return redirect("tournaments:detail", slug=slug)


@login_required
def my_registrations(request):
    """Show a user's tournament registrations."""
    from apps.registrations.models import Registration

    registrations = Registration.objects.filter(
        team__members__user=request.user,
        status=Registration.Status.ACCEPTED,
    ).select_related("team", "team__captain", "tournament").distinct()

    context = {
        "page_title": "My Registrations | ArenaHub",
        "registrations": registrations,
    }
    return render(request, "tournaments/my_registrations.html", context)