"""Team management and public team profile views."""

import logging

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.teams.forms import TeamForm, TeamInviteForm
from apps.teams.models import Team, TeamInvitation, TeamMember
from apps.teams.permissions import team_captain_required
from apps.teams import services
from apps.teams.rules import check_registration_eligibility

logger = logging.getLogger("apps.teams")


def _error_text(exc) -> str:
    """Readable message list from any ValidationError."""
    return "; ".join(str(m) for m in exc.messages)


def _invitation_context(user):
    return {
        "pending_invitations": user.team_invitations.filter(
            status=TeamInvitation.Status.PENDING
        ).select_related("team", "inviter"),
    }


@login_required
def my_teams_view(request):
    """Teams the user belongs to, captains, and pending invitations."""
    memberships = (
        request.user.team_memberships.select_related("team", "team__organization")
        .filter(team__is_active=True)
        .order_by("-joined_at")
    )
    context = _invitation_context(request.user)
    context.update(
        {
            "page_title": "My Teams | ArenaHub",
            "memberships": memberships,
            "can_create_team": request.user.email_verified,
        }
    )
    return render(request, "teams/my_teams.html", context)


@login_required
def team_create_view(request):
    # Server-side gate: unverified accounts cannot create teams regardless of UI.
    if not request.user.email_verified:
        messages.error(request, "Verify your email address before creating a team.")
        return redirect("accounts:dashboard")

    form = TeamForm(request.POST or None, request.FILES or None, user=request.user)
    if request.method == "POST":
        if form.is_valid():
            try:
                team = services.create_team(
                    name=form.cleaned_data["name"],
                    tag=form.cleaned_data["tag"],
                    game=form.cleaned_data["game"],
                    captain=request.user,
                    organization=form.cleaned_data.get("organization"),
                    logo=form.cleaned_data.get("logo"),
                    max_players=form.cleaned_data["max_players"],
                    region=form.cleaned_data["region"],
                    description=form.cleaned_data["description"],
                    is_recruiting=form.cleaned_data["is_recruiting"],
                )
            except (ValidationError, IntegrityError) as exc:
                form.add_error(None, _error_text(exc))
            else:
                messages.success(request, f"{team.name} has been created. You are the captain.")
                return redirect("teams:detail", slug=team.slug)
        else:
            messages.error(request, "Please correct the highlighted fields.")
    return render(
        request,
        "teams/team_form.html",
        {"form": form, "page_title": "Create Team | ArenaHub", "is_create": True},
    )


def team_detail_view(request, slug):
    """Public team profile: details, roster, and history."""
    team = get_object_or_404(
        Team.objects.select_related("captain", "organization"), slug=slug, is_active=True
    )
    eligible, reasons = check_registration_eligibility(team)
    is_captain = team.is_captain(request.user)
    return render(
        request,
        "teams/detail.html",
        {
            "page_title": f"{team.name} | ArenaHub",
            "team": team,
            "members": team.members.select_related("user"),
            "history": team.history.select_related("actor")[:20],
            "is_captain": is_captain,
            "is_member": request.user.is_authenticated
            and team.members.filter(user=request.user).exists(),
            "eligible": eligible,
            "eligibility_reasons": reasons,
        },
    )


@team_captain_required
def team_edit_view(request, slug):
    """Captain-only team management: details, roster, and invitations."""
    team = request.team
    form = TeamForm(
        request.POST or None, request.FILES or None, instance=team, user=request.user
    )
    invite_form = TeamInviteForm()
    if request.method == "POST":
        if form.is_valid():
            try:
                changes = {
                    field: form.cleaned_data[field]
                    for field in form.changed_data
                    if field in form.cleaned_data
                }
                changes.pop("game", None)
                services.update_team(team, request.user, **changes)
            except ValidationError as exc:
                form.add_error(None, _error_text(exc))
            else:
                messages.success(request, "Team details updated.")
                return redirect("teams:edit", slug=slug)
        else:
            messages.error(request, "Please correct the highlighted fields.")

    return render(
        request,
        "teams/edit.html",
        {
            "page_title": f"Manage {team.name} | ArenaHub",
            "team": team,
            "form": form,
            "invite_form": invite_form,
            "members": team.members.select_related("user"),
            "sent_invitations": team.invitations.filter(
                status=TeamInvitation.Status.PENDING
            ).select_related("invitee")[:10],
        },
    )


@team_captain_required
@require_POST
def team_invite_view(request, slug):
    team = request.team
    form = TeamInviteForm(request.POST)
    if form.is_valid():
        try:
            invitation = services.create_invitation(
                team, form.invitee, request.user, form.cleaned_data["message"]
            )
        except ValidationError as exc:
            messages.error(request, _error_text(exc))
        else:
            messages.success(
                request, f"Invitation sent to {invitation.invitee}."
            )
    else:
        messages.error(request, "; ".join(form.errors.get("username", ["Invalid invitation."])))
    return redirect("teams:edit", slug=slug)


@login_required
@require_POST
def team_invite_respond_view(request, pk):
    invitation = get_object_or_404(
        TeamInvitation.objects.select_related("team"), pk=pk, invitee=request.user
    )
    accept = request.POST.get("action") == "accept"
    try:
        joined = services.respond_invitation(invitation, request.user, accept)
    except ValidationError as exc:
        messages.error(request, _error_text(exc))
    else:
        if joined:
            messages.success(request, f"You joined {invitation.team.name}.")
        else:
            messages.info(request, f"You declined the invitation to {invitation.team.name}.")
    return redirect("teams:my")


@team_captain_required
@require_POST
def team_invite_cancel_view(request, slug, pk):
    invitation = get_object_or_404(
        TeamInvitation, pk=pk, team=request.team, status=TeamInvitation.Status.PENDING
    )
    invitation.status = TeamInvitation.Status.CANCELLED
    invitation.responded_at = None
    invitation.save(update_fields=["status"])
    messages.success(request, f"Invitation for {invitation.invitee} cancelled.")
    return redirect("teams:edit", slug=slug)


@team_captain_required
@require_POST
def team_member_remove_view(request, slug, pk):
    member = get_object_or_404(TeamMember, pk=pk, team=request.team)
    try:
        services.remove_member(request.team, member, request.user)
    except ValidationError as exc:
        messages.error(request, _error_text(exc))
    else:
        messages.success(request, f"{member.user} was removed from the roster.")
    return redirect("teams:edit", slug=slug)


@team_captain_required
@require_POST
def team_transfer_captain_view(request, slug):
    member = get_object_or_404(TeamMember, pk=request.POST.get("member"), team=request.team)
    try:
        services.transfer_captaincy(request.team, member.user, request.user)
    except ValidationError as exc:
        messages.error(request, _error_text(exc))
    else:
        messages.success(request, f"{member.user} is now the captain of {request.team.name}.")
        return redirect("teams:detail", slug=slug)
    return redirect("teams:edit", slug=slug)


@login_required
@require_POST
def team_leave_view(request, slug):
    """A non-captain member leaves the team."""
    team = get_object_or_404(Team, slug=slug, is_active=True)
    if team.is_captain(request.user):
        messages.error(request, "Captains cannot leave. Transfer captaincy first.")
        return redirect("teams:detail", slug=slug)
    member = get_object_or_404(TeamMember, team=team, user=request.user)
    services.remove_member(team, member, request.user)
    messages.success(request, f"You left {team.name}.")
    return redirect("teams:my")
