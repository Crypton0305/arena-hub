"""Account views: authentication, profiles, organizer access, and admin panel.

All permission checks are enforced server-side via decorators in
``apps.accounts.permissions`` — frontend checks are cosmetic only.
"""

import logging

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import IntegrityError
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from apps.accounts.forms import (
    GameIDForm,
    LoginForm,
    MemberAddForm,
    OrganizerApplicationForm,
    OrganizationForm,
    ProfileForm,
    RegisterForm,
    SuspensionForm,
)
from apps.accounts.models import OrganizerApplication, PlayerGameID, User
from apps.accounts.permissions import (
    get_active_membership,
    org_manager_required,
    platform_admin_required,
)
from apps.accounts.services import (
    create_organization_from_application,
    mark_application_reviewed,
    send_verification_email,
    verify_email_token,
)
from apps.organizations.models import Organization, OrganizationMembership

logger = logging.getLogger("apps.accounts")


# ---------------------------------------------------------------------------
# Authentication: login, registration, logout
# ---------------------------------------------------------------------------


def _safe_redirect_target(request) -> str | None:
    """Return a validated `next` target from POST or GET, or None when unsafe."""
    candidate = request.POST.get("next") or request.GET.get("next")
    if candidate and url_has_allowed_host_and_scheme(
        candidate,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return candidate
    return None


def login_view(request):
    """Public login page with username-or-email support and validated redirects."""
    if request.user.is_authenticated:
        return redirect("accounts:dashboard")

    next_url = _safe_redirect_target(request)
    form = LoginForm(request.POST or None, request=request)

    if request.method == "POST":
        if form.is_valid():
            user = form.get_user()
            if not form.cleaned_data.get("remember_me"):
                request.session.set_expiry(0)
            login(request, user)
            logger.info("User %s signed in.", user.pk)
            messages.success(request, f"Welcome back, {user}! You are now signed in.")
            return redirect(next_url or "accounts:dashboard")
        messages.error(request, "Please correct the highlighted fields and try again.")

    return render(
        request,
        "accounts/login.html",
        {"form": form, "next": next_url or "", "page_title": "Log In | ArenaHub"},
    )


def register_view(request):
    """Public registration page creating Player or Organizer accounts."""
    if request.user.is_authenticated:
        return redirect("accounts:dashboard")

    form = RegisterForm(request.POST or None)

    if request.method == "POST":
        if form.is_valid():
            user = form.save()
            if not send_verification_email(request, user):
                messages.warning(
                    request,
                    "Your account was created, but the verification email could not "
                    "be sent. You can resend it from your dashboard.",
                )
            login(request, user)
            logger.info("New %s account created: %s", user.role, user.pk)
            messages.success(
                request,
                f"Welcome to ArenaHub, {user}! Your {user.get_role_display()} account is ready.",
            )
            return redirect("accounts:dashboard")
        messages.error(request, "Please correct the highlighted fields and try again.")

    return render(
        request,
        "accounts/register.html",
        {"form": form, "page_title": "Create Account | ArenaHub"},
    )


def suspended_view(request):
    """Landing page shown when a live session is terminated by suspension."""
    return render(
        request,
        "accounts/suspended.html",
        {"page_title": "Account Suspended | ArenaHub"},
    )


# ---------------------------------------------------------------------------
# Email verification
# ---------------------------------------------------------------------------


def verify_email_view(request, token):
    """Confirm a signed email verification token and mark the address verified."""
    user, error = verify_email_token(token)
    if user is None:
        reason_messages = {
            "expired": "This verification link has expired. Please request a new one.",
            "invalid": "This verification link is invalid or was already used.",
            "unknown_user": "This verification link no longer matches an account.",
        }
        messages.error(request, reason_messages.get(error, "Invalid verification link."))
        return redirect("core:home")

    if user.email_verified:
        messages.info(request, "Your email address is already verified.")
    else:
        user.email_verified = True
        user.save(update_fields=["email_verified", "updated_at"])
        messages.success(
            request, "Your email address has been verified. Thank you!"
        )
        logger.info("Email verified for user %s.", user.pk)

    if request.user.is_authenticated and request.user.pk == user.pk:
        return redirect("accounts:dashboard")
    return redirect("accounts:login")


@login_required
@require_POST
def resend_verification_view(request):
    """Re-send the email verification link for the signed-in user."""
    if request.user.email_verified:
        messages.info(request, "Your email address is already verified.")
        return redirect("accounts:dashboard")

    if send_verification_email(request, request.user):
        messages.success(request, "A new verification email has been sent.")
    else:
        messages.error(
            request,
            "The verification email could not be sent. Please try again later.",
        )
    return redirect("accounts:dashboard")


# ---------------------------------------------------------------------------
# Dashboard & profile
# ---------------------------------------------------------------------------


def _account_sidebar_context(user):
    """Shared context for dashboard/profile pages."""
    return {
        "memberships": user.org_memberships.select_related("organization").filter(
            is_active=True
        ),
        "applications": user.organizer_applications.all()[:5],
        "game_ids": user.game_ids.all(),
        "pending_application": user.organizer_applications.filter(
            status=OrganizerApplication.Status.PENDING
        ).first(),
    }


@login_required
def dashboard_view(request):
    """Role-aware account hub for players, organizers, and admins."""
    context = _account_sidebar_context(request.user)
    context.update(
        {
            "page_title": "Dashboard | ArenaHub",
            "managed_memberships": context["memberships"].filter(
                role__in=OrganizationMembership.MANAGER_ROLES
            ),
        }
    )
    return render(request, "accounts/dashboard.html", context)


@login_required
def profile_detail_view(request):
    """The signed-in user's own profile with game IDs and memberships."""
    context = _account_sidebar_context(request.user)
    context.update({"page_title": "My Profile | ArenaHub"})
    return render(request, "accounts/profile.html", context)


@login_required
def profile_edit_view(request):
    """Edit profile fields; email changes reset verification and re-send mail."""
    original_email = request.user.email
    form = ProfileForm(
        request.POST or None, request.FILES or None, instance=request.user
    )

    if request.method == "POST":
        if form.is_valid():
            user = form.save()
            email_changed = user.email != original_email
            if email_changed:
                user.email_verified = False
                user.save(update_fields=["email_verified", "updated_at"])
                if send_verification_email(request, user):
                    messages.success(
                        request,
                        "Profile updated. A verification email was sent to your new address.",
                    )
                else:
                    messages.warning(
                        request,
                        "Profile updated, but the verification email could not be "
                        "sent. You can resend it from your dashboard.",
                    )
            else:
                messages.success(request, "Profile updated successfully.")
            return redirect("accounts:profile")
        messages.error(request, "Please correct the highlighted fields and try again.")

    return render(
        request,
        "accounts/profile_form.html",
        {"form": form, "page_title": "Edit Profile | ArenaHub"},
    )


@login_required
def game_id_add_view(request):
    """Add a game-specific player identifier."""
    if request.user.game_ids.count() >= PlayerGameID.MAX_GAME_IDS_PER_USER:
        messages.error(
            request,
            f"You can store a maximum of {PlayerGameID.MAX_GAME_IDS_PER_USER} game IDs.",
        )
        return redirect("accounts:profile")

    form = GameIDForm(request.POST or None, user=request.user)
    if request.method == "POST":
        if form.is_valid():
            game_id = form.save(commit=False)
            game_id.user = request.user
            game_id.save()
            messages.success(request, "Game ID added to your profile.")
            return redirect("accounts:profile")
        messages.error(request, "Please correct the highlighted fields and try again.")

    return render(
        request,
        "accounts/game_id_form.html",
        {"form": form, "page_title": "Add Game ID | ArenaHub"},
    )


@login_required
def game_id_delete_view(request, pk):
    """Remove one of the user's own game IDs (confirmation + POST delete)."""
    game_id = get_object_or_404(PlayerGameID, pk=pk, user=request.user)
    if request.method == "POST":
        game_id.delete()
        messages.success(request, "Game ID removed.")
        return redirect("accounts:profile")
    return render(
        request,
        "accounts/game_id_confirm_delete.html",
        {"game_id": game_id, "page_title": "Remove Game ID | ArenaHub"},
    )


# ---------------------------------------------------------------------------
# Organizer access: application, dashboard, organization management
# ---------------------------------------------------------------------------


@login_required
def organizer_apply_view(request):
    """Submit an organizer application for administrator review."""
    if request.user.has_organizer_access:
        messages.info(
            request, "You already manage an organization on ArenaHub."
        )
        return redirect("accounts:organizer_dashboard")

    if request.user.organizer_applications.filter(
        status=OrganizerApplication.Status.PENDING
    ).exists():
        messages.warning(
            request,
            "Your organizer application is awaiting administrator review.",
        )
        return redirect("accounts:organizer_dashboard")

    form = OrganizerApplicationForm(request.POST or None)
    if request.method == "POST":
        if form.is_valid():
            application = form.save(commit=False)
            application.user = request.user
            application.save()
            messages.success(
                request,
                "Your organizer application has been submitted for review.",
            )
            logger.info(
                "Organizer application %s submitted by user %s.",
                application.pk,
                request.user.pk,
            )
            return redirect("accounts:organizer_dashboard")
        messages.error(request, "Please correct the highlighted fields and try again.")

    return render(
        request,
        "accounts/organizer_apply.html",
        {"form": form, "page_title": "Become an Organizer | ArenaHub"},
    )


@login_required
def organizer_dashboard_view(request):
    """Organizer hub listing managed organizations and application status."""
    context = _account_sidebar_context(request.user)
    context.update(
        {
            "page_title": "Organizer Dashboard | ArenaHub",
            "managed_memberships": request.user.org_memberships.filter(
                is_active=True,
                role__in=OrganizationMembership.MANAGER_ROLES,
            ).select_related("organization"),
        }
    )
    return render(request, "accounts/organizer_dashboard.html", context)


@org_manager_required
def organization_manage_view(request, slug):
    """Organization settings and member roster (owner/manager or platform admin)."""
    organization = request.organization
    members = organization.memberships.select_related("user").order_by(
        "joined_at"
    )
    form = OrganizationForm(request.POST or None, request.FILES or None, instance=organization)

    if request.method == "POST":
        if form.is_valid():
            form.save()
            messages.success(request, "Organization settings updated.")
            return redirect("accounts:organization_manage", slug=slug)
        messages.error(request, "Please correct the highlighted fields and try again.")

    return render(
        request,
        "accounts/organization_manage.html",
        {
            "page_title": f"Manage {organization.name} | ArenaHub",
            "organization": organization,
            "form": form,
            "members": members,
            "is_owner": request.is_org_owner,
        },
    )


@org_manager_required
def member_add_view(request, slug):
    """Add an existing user to the organization (owner/manager or platform admin)."""
    organization = request.organization
    is_owner = request.is_org_owner

    manager_role = (OrganizationMembership.OrgRole.MANAGER, OrganizationMembership.OrgRole.MANAGER.label)
    member_role = (OrganizationMembership.OrgRole.MEMBER, OrganizationMembership.OrgRole.MEMBER.label)
    available_roles = [manager_role, member_role] if is_owner else [member_role]

    form = MemberAddForm(request.POST or None, available_roles=available_roles)

    if request.method == "POST":
        if form.is_valid():
            member_user = form.member_user
            role = form.cleaned_data["role"]
            existing = organization.memberships.filter(user=member_user).first()
            if existing is not None and existing.is_active:
                messages.error(
                    request, f"{member_user} is already a member of {organization.name}."
                )
            elif existing is not None:
                existing.is_active = True
                existing.role = role
                existing.save(update_fields=["is_active", "role", "updated_at"])
                messages.success(
                    request, f"{member_user} has rejoined {organization.name}."
                )
            else:
                OrganizationMembership.objects.create(
                    organization=organization, user=member_user, role=role
                )
                messages.success(
                    request,
                    f"{member_user} was added to {organization.name} as {role}.",
                )
            return redirect("accounts:organization_manage", slug=slug)
        messages.error(request, "Please correct the highlighted fields and try again.")

    return render(
        request,
        "accounts/member_add.html",
        {
            "page_title": f"Add Member — {organization.name} | ArenaHub",
            "organization": organization,
            "form": form,
            "is_owner": is_owner,
        },
    )


@org_manager_required
@require_POST
def member_update_view(request, slug, pk):
    """Change a member's role or active state (owner or platform admin only)."""
    organization = request.organization
    if not request.is_org_owner:
        raise PermissionDenied("Only organization owners can change member roles.")

    membership = get_object_or_404(
        OrganizationMembership, pk=pk, organization=organization
    )
    if membership.user == request.user:
        messages.error(request, "You cannot change your own owner membership.")
        return redirect("accounts:organization_manage", slug=slug)
    if membership.role == OrganizationMembership.OrgRole.OWNER:
        raise PermissionDenied("Organization owners cannot be modified by other members.")

    new_role = request.POST.get("role", membership.role)
    if new_role not in (OrganizationMembership.OrgRole.MANAGER, OrganizationMembership.OrgRole.MEMBER):
        messages.error(request, "Invalid role selection.")
        return redirect("accounts:organization_manage", slug=slug)

    membership.role = new_role
    membership.is_active = request.POST.get("is_active") == "on"
    membership.save()
    messages.success(
        request, f"{membership.user} is now a {new_role} of {organization.name}."
    )
    return redirect("accounts:organization_manage", slug=slug)


@org_manager_required
@require_POST
def member_remove_view(request, slug, pk):
    """Remove a member; owners remove others, non-owners may leave themselves."""
    organization = request.organization
    membership = get_object_or_404(
        OrganizationMembership, pk=pk, organization=organization
    )
    is_self = membership.user == request.user
    requester_is_owner = request.is_org_owner

    if is_self:
        if membership.role == OrganizationMembership.OrgRole.OWNER:
            messages.error(
                request, "Owners cannot leave their own organization."
            )
            return redirect("accounts:organization_manage", slug=slug)
        membership.delete()
        messages.success(request, f"You have left {organization.name}.")
        return redirect("accounts:organizer_dashboard")

    if not requester_is_owner:
        raise PermissionDenied("Only organization owners can remove other members.")
    if membership.role == OrganizationMembership.OrgRole.OWNER:
        raise PermissionDenied("Organization owners cannot be removed.")

    membership.delete()
    messages.success(request, f"{membership.user} was removed from {organization.name}.")
    return redirect("accounts:organization_manage", slug=slug)


# ---------------------------------------------------------------------------
# Platform administrator panel
# ---------------------------------------------------------------------------


@platform_admin_required
def admin_panel_view(request):
    """Platform administration hub with key statistics."""
    context = {
        "page_title": "Admin Panel | ArenaHub",
        "stats": {
            "total_users": User.objects.count(),
            "suspended_users": User.objects.filter(is_suspended=True).count(),
            "unverified_emails": User.objects.filter(email_verified=False).count(),
            "total_organizations": Organization.objects.count(),
            "pending_applications": OrganizerApplication.objects.filter(
                status=OrganizerApplication.Status.PENDING
            ).count(),
        },
        "recent_applications": OrganizerApplication.objects.select_related("user")[:5],
        "recent_users": User.objects.order_by("-date_joined")[:5],
    }
    return render(request, "accounts/admin_panel.html", context)


@platform_admin_required
def admin_applications_view(request):
    """Review organizer applications: approve creates org + owner membership."""
    if request.method == "POST":
        application = get_object_or_404(
            OrganizerApplication, pk=request.POST.get("application_id")
        )
        action = request.POST.get("action")
        notes = request.POST.get("review_notes", "").strip()[:500]

        if application.status != OrganizerApplication.Status.PENDING:
            messages.error(request, "That application has already been reviewed.")
        elif action == "approve":
            if Organization.objects.filter(name=application.organization_name).exists():
                messages.error(
                    request,
                    "An organization with that name already exists. Ask the "
                    "applicant to resubmit with a unique name.",
                )
            else:
                organization = create_organization_from_application(
                    application, request.user
                )
                application.status = OrganizerApplication.Status.APPROVED
                application.review_notes = notes
                mark_application_reviewed(application, request.user)
                messages.success(
                    request,
                    f"Approved — {organization.name} created with "
                    f"{application.user} as owner.",
                )
        elif action == "reject":
            application.status = OrganizerApplication.Status.REJECTED
            application.review_notes = notes
            mark_application_reviewed(application, request.user)
            messages.success(request, f"Application from {application.user} rejected.")
        else:
            messages.error(request, "Unknown review action.")
        return redirect("accounts:admin_applications")

    pending = OrganizerApplication.objects.filter(
        status=OrganizerApplication.Status.PENDING
    ).select_related("user")
    decided = OrganizerApplication.objects.exclude(
        status=OrganizerApplication.Status.PENDING
    ).select_related("user", "reviewed_by")[:15]

    return render(
        request,
        "accounts/admin_applications.html",
        {
            "page_title": "Organizer Applications | ArenaHub",
            "pending_applications": pending,
            "decided_applications": decided,
            "suspension_form": SuspensionForm(),
        },
    )


@platform_admin_required
def admin_users_view(request):
    """User management list with search (suspension handled on detail page)."""
    search = request.GET.get("q", "").strip()
    users = User.objects.all()
    if search:
        from django.db.models import Q

        users = users.filter(Q(username__icontains=search) | Q(email__icontains=search))

    paginator = Paginator(users.order_by("username"), 20)
    page_obj = paginator.get_page(request.GET.get("page"))

    return render(
        request,
        "accounts/admin_users.html",
        {
            "page_title": "User Management | ArenaHub",
            "page_obj": page_obj,
            "is_paginated": page_obj.has_other_pages(),
            "query_params": request.GET.dict(),
            "search_query": search,
            "total_users": paginator.count,
        },
    )


@platform_admin_required
def admin_user_detail_view(request, pk):
    """User detail with suspension controls (superuser targets protected)."""
    target_user = get_object_or_404(User, pk=pk)
    can_modify = (
        target_user != request.user
        and (not target_user.is_superuser or request.user.is_superuser)
    )
    return render(
        request,
        "accounts/admin_user_detail.html",
        {
            "page_title": f"User — {target_user} | ArenaHub",
            "target_user": target_user,
            "can_modify": can_modify,
            "suspension_form": SuspensionForm(),
            "memberships": target_user.org_memberships.select_related("organization"),
            "applications": target_user.organizer_applications.all()[:5],
        },
    )


@platform_admin_required
@require_POST
def admin_user_suspend_view(request, pk):
    """Suspend or reactivate a user account (POST only)."""
    target_user = get_object_or_404(User, pk=pk)

    if target_user == request.user:
        messages.error(request, "You cannot suspend or reactivate your own account.")
        return redirect("accounts:admin_user_detail", pk=pk)
    if target_user.is_superuser and not request.user.is_superuser:
        raise PermissionDenied("Only superusers can modify superuser accounts.")

    action = request.POST.get("action", "suspend")
    if action == "suspend":
        form = SuspensionForm(request.POST)
        if form.is_valid():
            target_user.is_suspended = True
            target_user.suspension_reason = form.cleaned_data["reason"]
            target_user.suspended_at = timezone.now()
            target_user.save(
                update_fields=[
                    "is_suspended",
                    "suspension_reason",
                    "suspended_at",
                    "updated_at",
                ]
            )
            logger.info("User %s suspended by admin %s.", target_user.pk, request.user.pk)
            messages.success(
                request,
                f"{target_user} has been suspended. Their live sessions will be "
                "terminated automatically.",
            )
        else:
            messages.error(
                request, "A suspension reason is required (max 500 characters)."
            )
    elif action == "reactivate":
        target_user.is_suspended = False
        target_user.suspension_reason = ""
        target_user.suspended_at = None
        target_user.save(
            update_fields=[
                "is_suspended",
                "suspension_reason",
                "suspended_at",
                "updated_at",
            ]
        )
        logger.info("User %s reactivated by admin %s.", target_user.pk, request.user.pk)
        messages.success(request, f"{target_user} has been reactivated.")
    else:
        messages.error(request, "Unknown action.")

    return redirect("accounts:admin_user_detail", pk=pk)
