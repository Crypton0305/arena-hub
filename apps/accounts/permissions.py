"""Server-side permission enforcement for ArenaHub accounts.

All access control is enforced in Python view decorators — frontend role
checks are cosmetic only. Anonymous users are redirected to the login page;
authenticated users without the required authority raise ``PermissionDenied``
which renders the branded 403 page.
"""

from functools import wraps

from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404

from apps.organizations.models import Organization, OrganizationMembership


def platform_admin_required(view_func):
    """Allow only platform administrators (role=admin or superuser)."""

    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path())
        if not request.user.is_platform_admin:
            raise PermissionDenied("Platform administrator access is required.")
        return view_func(request, *args, **kwargs)

    return _wrapped


def get_active_membership(user, organization):
    """Return the user's active membership in an organization, or None."""
    return OrganizationMembership.objects.filter(
        organization=organization, user=user, is_active=True
    ).first()


def org_manager_required(view_func):
    """Require active owner/manager membership in the URL's organization.

    Platform administrators may manage any active organization. Players and
    organizers who do not hold an active owner/manager membership in the
    requested organization receive HTTP 403 Forbidden.
    """

    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path())

        slug = kwargs.get("slug")
        organization = get_object_or_404(Organization, slug=slug, is_active=True)

        if request.user.is_platform_admin:
            request.organization = organization
            request.membership = get_active_membership(request.user, organization)
            request.is_org_owner = True
            return view_func(request, *args, **kwargs)

        membership = OrganizationMembership.objects.filter(
            organization=organization,
            user=request.user,
            is_active=True,
            role__in=OrganizationMembership.MANAGER_ROLES,
        ).first()
        if membership is None:
            raise PermissionDenied(
                "You need owner or manager access to this organization."
            )

        request.organization = organization
        request.membership = membership
        request.is_org_owner = membership.role == OrganizationMembership.OrgRole.OWNER
        return view_func(request, *args, **kwargs)

    return _wrapped
