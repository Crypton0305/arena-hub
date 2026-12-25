"""Authentication backends for ArenaHub."""

from django.contrib.auth.backends import ModelBackend


class ActiveUserBackend(ModelBackend):
    """ModelBackend that rejects suspended accounts at login.

    Deactivated (``is_active=False``) accounts are rejected by ``ModelBackend``.
    Suspended (``is_suspended=True``) accounts are rejected here in
    ``authenticate()`` while remaining visible to ``get_user()`` so
    ``SuspensionMiddleware`` can terminate live sessions and redirect the user
    to the suspension notice page.
    """

    def authenticate(self, request, username=None, password=None, **kwargs):
        user = super().authenticate(request, username=username, password=password, **kwargs)
        if user is None or getattr(user, "is_suspended", False):
            return None
        return user
