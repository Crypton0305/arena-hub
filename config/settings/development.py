"""Local development settings for ArenaHub (SQLite, DEBUG enabled)."""

from .base import *  # noqa: F401, F403
from .base import BASE_DIR, env

DEBUG = env.bool("DEBUG", default=True)

ALLOWED_HOSTS = env.list(
    "ALLOWED_HOSTS",
    default=["localhost", "127.0.0.1", "[::1]"],
)

# Local SQLite database
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

# Print emails to the terminal during local development
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

# Relax HTTPS-only cookies for local HTTP development
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False
