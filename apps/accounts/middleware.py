"""Middleware enforcing account suspension on live sessions."""

import logging

from django.contrib.auth import logout
from django.shortcuts import redirect

logger = logging.getLogger("apps.accounts")

# Paths a suspended user may still access (static assets and the logout /
# suspended landing pages themselves).
SUSPENSION_EXEMPT_PREFIXES = (
    "/accounts/logout/",
    "/accounts/suspended/",
)


class SuspensionMiddleware:
    """Log out and redirect any authenticated user flagged as suspended.

    Suspension is enforced server-side: an administrator can flag an account
    while the session is live, and this middleware invalidates the session on
    the user's very next request. Never rely on frontend role checks.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_view(self, request, view_func, view_args, view_kwargs):
        user = getattr(request, "user", None)
        if user is None or not user.is_authenticated:
            return None

        if not user.is_suspended:
            return None

        path = request.path
        for prefix in SUSPENSION_EXEMPT_PREFIXES:
            if path.startswith(prefix):
                return None

        logger.info("Suspended user %s session terminated at %s.", user.pk, path)
        logout(request)
        return redirect("accounts:suspended")
