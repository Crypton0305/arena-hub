"""Organization views: public directory (preview data) plus organization
creation, profile editing, staff invitations, and verification.

Management pages are enforced server-side by ``org_manager_required``.
"""

import logging

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.accounts.permissions import org_manager_required, platform_admin_required
from apps.accounts.services import _unique_organization_slug
from apps.core import preview_data
from apps.organizations.forms import OrganizationForm, StaffInviteForm
from apps.organizations.models import (
    Organization,
    OrganizationInvitation,
    OrganizationMembership,
)

logger = logging.getLogger("apps.organizations")

STATUS_FILTERS = ("upcoming", "ongoing", "completed")


# ---------------------------------------------------------------------------
# Public directory pages (preview data)
# ---------------------------------------------------------------------------


def organization_list(request):
    """Organization directory with search across names and taglines."""
    organizations = preview_data.get_organizations()
    search = request.GET.get("q", "").strip()
    if search:
        needle = search.lower()
        organizations = [
            o
            for o in organizations
            if needle in o["name"].lower()
            or needle in o["tagline"].lower()
            or needle in o["region"].lower()
        ]

    return render(
        request,
        "organizations/list.html",
        {
            "page_title": "Organizations — Verified Esports Organizers | ArenaHub",
            "organizations": organizations,
            "search_query": search,
            "total_organizations": len(preview_data.get_organizations()),
        },
    )


def organization_detail(request, slug):
    """Organization profile with organizer info and published tournament listings."""
    organization = preview_data.get_organization_by_slug(slug)
    if organization is None:
        raise Http404(f"No organization found matching slug {slug!r}.")

    published = preview_data.get_tournaments_for_organizer(slug)
    status_counts = {
        "": len(published),
        "upcoming": sum(1 for t in published if t["status"] == "upcoming"),
        "ongoing": sum(1 for t in published if t["status"] == "ongoing"),
        "completed": sum(1 for t in published if t["status"] == "completed"),
    }

    status = request.GET.get("status", "")
    if status not in STATUS_FILTERS:
        status = ""
    filtered = published if not status else [t for t in published if t["status"] == status]

    return render(
        request,
        "organizations/detail.html",
        {
            "page_title": f"{organization['name']} | ArenaHub",
            "organization": organization,
            "tournaments": filtered,
            "status_counts": status_counts,
            "active_status": status,
        },
    )


# ---------------------------------------------------------------------------
# My organizations & creation
# ---------------------------------------------------------------------------


def _can_create_organization(user) -> bool:
    """Organizers and admins create directly; players use the application flow."""
    return user.role in (user.Role.ORGANIZER, user.Role.ADMIN) or user.has_organizer_access


@login_required
def my_organizations_view(request):
    """Organizations the user belongs to, plus pending staff invitations."""
    memberships = (
        request.user.org_memberships.filter(is_active=True)
        .select_related("organization")
        .order_by("organization__name")
    )
    pending = request.user.org_invitations.filter(
        status=OrganizationInvitation.Status.PENDING
    ).select_related("organization", "inviter")
    return render(
        request,
        "organizations/my.html",
        {
            "page_title": "My Organizations | ArenaHub",
            "memberships": memberships,
            "pending_invitations": pending,
            "can_create": _can_create_organization(request.user),
        },
    )


@login_required
def organization_create_view(request):
    if not _can_create_organization(request.user):
        messages.info(
            request,
            "Apply to become an organizer first — administrators review every new organization.",
        )
        return redirect("accounts:organizer_apply")

    form = OrganizationForm(request.POST or None, request.FILES or None)
    if request.method == "POST":
        if form.is_valid():
            organization = form.save(commit=False)
            organization.slug = _unique_organization_slug(organization.name)
            organization.created_by = request.user
            organization.is_verified = False
            try:
                organization.save()
            except IntegrityError:
                form.add_error("name", "An organization with this name already exists.")
            else:
                OrganizationMembership.objects.create(
                    organization=organization,
                    user=request.user,
                    role=OrganizationMembership.OrgRole.OWNER,
                )
                messages.success(request, f"{organization.name} has been created.")
                return redirect("organizations:edit", slug=organization.slug)
        else:
            messages.error(request, "Please correct the highlighted fields.")

    return render(
        request,
        "organizations/form.html",
        {"form": form, "page_title": "Create Organization | ArenaHub", "is_create": True},
    )


# ---------------------------------------------------------------------------
# Management
# ---------------------------------------------------------------------------


@org_manager_required
def organization_edit_view(request, slug):
    """Organization profile, staff roster, and sent invitations."""
    organization = request.organization
    is_owner = request.is_org_owner
    manager = OrganizationMembership.OrgRole.MANAGER
    member = OrganizationMembership.OrgRole.MEMBER
    available_roles = [(manager, manager.label), (member, member.label)] if is_owner else [
        (member, member.label)
    ]

    if request.method == "POST":
        form = OrganizationForm(
            request.POST, request.FILES, instance=organization
        )
        if form.is_valid():
            form.save()
            messages.success(request, "Organization profile updated.")
            return redirect("organizations:edit", slug=slug)
        messages.error(request, "Please correct the highlighted fields.")
    else:
        form = OrganizationForm(instance=organization)

    return render(
        request,
        "organizations/edit.html",
        {
            "page_title": f"Manage {organization.name} | ArenaHub",
            "organization": organization,
            "form": form,
            "is_owner": is_owner,
            "staff": organization.memberships.select_related("user").order_by("joined_at"),
            "invitations": organization.invitations.filter(
                status=OrganizationInvitation.Status.PENDING
            ).select_related("invitee")[:10],
            "invite_form": StaffInviteForm(available_roles=available_roles, organization=organization),
            "teams": organization.teams.filter(is_active=True).select_related("captain"),
        },
    )


@org_manager_required
@require_POST
def organization_invite_view(request, slug):
    """Invite staff. Owners may invite managers; managers may invite members only."""
    organization = request.organization
    is_owner = request.is_org_owner
    manager = OrganizationMembership.OrgRole.MANAGER
    member = OrganizationMembership.OrgRole.MEMBER
    allowed = {manager, member} if is_owner else {member}
    available_roles = [(r, r.label) for r in allowed]

    form = StaffInviteForm(
        request.POST, available_roles=available_roles, organization=organization
    )
    if form.is_valid() and form.cleaned_data["role"] in allowed:
        try:
            OrganizationInvitation.objects.create(
                organization=organization,
                invitee=form.invitee,
                inviter=request.user,
                role=form.cleaned_data["role"],
            )
        except IntegrityError:
            messages.error(request, "That user already has a pending invitation.")
        else:
            messages.success(request, f"Invitation sent to {form.invitee}.")
    else:
        messages.error(request, "Please correct the highlighted invitation fields.")
    return redirect("organizations:edit", slug=slug)


@login_required
@require_POST
def organization_invite_respond_view(request, pk):
    """Accept or decline a staff invitation addressed to the signed-in user."""
    invitation = get_object_or_404(
        OrganizationInvitation.objects.select_related("organization"),
        pk=pk,
        invitee=request.user,
    )
    if not invitation.is_pending:
        messages.error(request, "This invitation is no longer active.")
        return redirect("organizations:my")

    if request.POST.get("action") == "accept":
        if invitation.organization.memberships.filter(user=request.user, is_active=True).exists():
            messages.error(request, "You are already a member of this organization.")
            return redirect("organizations:my")
        membership = invitation.organization.memberships.filter(user=request.user).first()
        if membership:
            membership.is_active = True
            membership.role = invitation.role
            membership.save(update_fields=["is_active", "role", "updated_at"])
        else:
            OrganizationMembership.objects.create(
                organization=invitation.organization,
                user=request.user,
                role=invitation.role,
            )
        invitation.status = OrganizationInvitation.Status.ACCEPTED
        invitation.responded_at = timezone.now()
        invitation.save(update_fields=["status", "responded_at"])
        messages.success(
            request, f"You joined {invitation.organization.name} as {invitation.get_role_display()}."
        )
    else:
        invitation.status = OrganizationInvitation.Status.DECLINED
        invitation.responded_at = timezone.now()
        invitation.save(update_fields=["status", "responded_at"])
        messages.info(request, "Invitation declined.")
    return redirect("organizations:my")


@org_manager_required
@require_POST
def organization_invite_cancel_view(request, slug, pk):
    invitation = get_object_or_404(
        OrganizationInvitation,
        pk=pk,
        organization=request.organization,
        status=OrganizationInvitation.Status.PENDING,
    )
    invitation.status = OrganizationInvitation.Status.CANCELLED
    invitation.save(update_fields=["status"])
    messages.success(request, f"Invitation for {invitation.invitee} cancelled.")
    return redirect("organizations:edit", slug=slug)


@platform_admin_required
@require_POST
def organization_verify_view(request, slug):
    """Toggle verification status (platform administrators only)."""
    organization = get_object_or_404(Organization, slug=slug)
    organization.is_verified = not organization.is_verified
    organization.approved_by = request.user if organization.is_verified else None
    organization.save(update_fields=["is_verified", "approved_by", "updated_at"])
    state = "verified" if organization.is_verified else "unverified"
    messages.success(request, f"{organization.name} is now {state}.")
    return redirect("organizations:edit", slug=slug)
