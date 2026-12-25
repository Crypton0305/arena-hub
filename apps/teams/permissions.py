"""Server-side team permissions. Frontend checks are cosmetic only."""

from functools import wraps

from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404

from apps.teams.models import Team


def team_captain_required(view_func):
    """Require the signed-in user to captain the URL's team (slug kwarg).

    Platform administrators may manage any team. Everyone else gets 403.
    Attaches the team as ``request.team``.
    """

    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path())
        team = get_object_or_404(Team, slug=kwargs.get("slug"), is_active=True)
        if not (team.is_captain(request.user) or request.user.is_platform_admin):
            raise PermissionDenied("Only the team captain can manage this team.")
        request.team = team
        return view_func(request, *args, **kwargs)

    return _wrapped


def team_member_required(view_func):
    """Require membership (or platform admin) for the URL's team."""

    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path())
        team = get_object_or_404(Team, slug=kwargs.get("slug"), is_active=True)
        is_member = team.members.filter(user=request.user).exists()
        if not (is_member or request.user.is_platform_admin):
            raise PermissionDenied("Only team members can access this page.")
        request.team = team
        return view_func(request, *args, **kwargs)

    return _wrapped
