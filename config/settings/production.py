"""Production settings for ArenaHub (PostgreSQL, Cloudinary, hardened security)."""

import logging

from django.core.exceptions import ImproperlyConfigured

from .base import *  # noqa: F401, F403
from .base import env

logger = logging.getLogger("apps.core")

DEBUG = False

# Secret key MUST be provided in production
SECRET_KEY = env("SECRET_KEY")
if SECRET_KEY.startswith("django-insecure-"):
    raise ImproperlyConfigured(
        "SECRET_KEY must be set to a strong, non-insecure value in production."
    )

ALLOWED_HOSTS = env.list("ALLOWED_HOSTS", default=[])
if not ALLOWED_HOSTS:
    raise ImproperlyConfigured(
        "ALLOWED_HOSTS must be configured in production."
    )

# -----------------------------------------------------------------------------
# PostgreSQL Database Configuration
# Supports either DATABASE_URL or explicit POSTGRES_* environment variables.
# -----------------------------------------------------------------------------
DATABASE_URL = env("DATABASE_URL", default="")
if DATABASE_URL:
    db_config = env.db("DATABASE_URL")
    db_config.setdefault("CONN_MAX_AGE", env.int("POSTGRES_CONN_MAX_AGE", default=60))
    db_config.setdefault("CONN_HEALTH_CHECKS", True)
    DATABASES = {"default": db_config}
else:
    postgres_db = env("POSTGRES_DB", default="")
    if not postgres_db:
        raise ImproperlyConfigured(
            "Production requires either DATABASE_URL or POSTGRES_DB/POSTGRES_USER/POSTGRES_PASSWORD/POSTGRES_HOST."
        )
    db_options = {}
    sslmode = env("POSTGRES_SSLMODE", default="require")
    if sslmode:
        db_options["sslmode"] = sslmode

    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": postgres_db,
            "USER": env("POSTGRES_USER"),
            "PASSWORD": env("POSTGRES_PASSWORD"),
            "HOST": env("POSTGRES_HOST", default="localhost"),
            "PORT": env("POSTGRES_PORT", default="5432"),
            "CONN_MAX_AGE": env.int("POSTGRES_CONN_MAX_AGE", default=60),
            "CONN_HEALTH_CHECKS": True,
            "OPTIONS": db_options,
        }
    }

# -----------------------------------------------------------------------------
# Static & Media Storage (WhiteNoise + Cloudinary)
# -----------------------------------------------------------------------------
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    *MIDDLEWARE[1:],
]

CLOUDINARY_URL = env("CLOUDINARY_URL", default="")
CLOUDINARY_CLOUD_NAME = env("CLOUDINARY_CLOUD_NAME", default="")
CLOUDINARY_API_KEY = env("CLOUDINARY_API_KEY", default="")
CLOUDINARY_API_SECRET = env("CLOUDINARY_API_SECRET", default="")

has_cloudinary = bool(
    CLOUDINARY_URL
    or (CLOUDINARY_CLOUD_NAME and CLOUDINARY_API_KEY and CLOUDINARY_API_SECRET)
)

if has_cloudinary:
    INSTALLED_APPS = [
        "cloudinary_storage",
        *INSTALLED_APPS,
    ]
    # Deduplicate cloudinary_storage while keeping it before django.contrib.staticfiles
    seen = set()
    deduped_apps = []
    for app in INSTALLED_APPS:
        if app not in seen:
            seen.add(app)
            deduped_apps.append(app)
    INSTALLED_APPS = deduped_apps

    CLOUDINARY_STORAGE = {
        "CLOUDINARY_URL": CLOUDINARY_URL,
        "CLOUDINARY_CLOUD_NAME": CLOUDINARY_CLOUD_NAME,
        "CLOUDINARY_API_KEY": CLOUDINARY_API_KEY,
        "CLOUDINARY_API_SECRET": CLOUDINARY_API_SECRET,
    }
    DEFAULT_STORAGE_BACKEND = "cloudinary_storage.storage.MediaCloudinaryStorage"
else:
    logger.warning(
        "Cloudinary environment variables not set; falling back to local FileSystemStorage."
    )
    DEFAULT_STORAGE_BACKEND = "django.core.files.storage.FileSystemStorage"

STORAGES = {
    "default": {
        "BACKEND": DEFAULT_STORAGE_BACKEND,
    },
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",  # <-- line 116
    },
}

# -----------------------------------------------------------------------------
# Email (SMTP in production when EMAIL_HOST is configured)
# -----------------------------------------------------------------------------
EMAIL_HOST = env("EMAIL_HOST", default="")
if EMAIL_HOST:
    EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
    EMAIL_PORT = env.int("EMAIL_PORT", default=587)
    EMAIL_HOST_USER = env("EMAIL_HOST_USER", default="")
    EMAIL_HOST_PASSWORD = env("EMAIL_HOST_PASSWORD", default="")
    EMAIL_USE_TLS = env.bool("EMAIL_USE_TLS", default=True)

# -----------------------------------------------------------------------------
# Production Security Hardening
# -----------------------------------------------------------------------------
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = env.bool("SECURE_SSL_REDIRECT", default=True)
SESSION_COOKIE_SECURE = env.bool("SESSION_COOKIE_SECURE", default=True)
CSRF_COOKIE_SECURE = env.bool("CSRF_COOKIE_SECURE", default=True)
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_HSTS_SECONDS = env.int("SECURE_HSTS_SECONDS", default=31536000)
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
