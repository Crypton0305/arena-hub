"""Base Django settings for ArenaHub.

Environment-specific overrides live in:
- config/settings/development.py
- config/settings/production.py
"""

from pathlib import Path

import environ

# Build paths inside the project: BASE_DIR -> repository root
BASE_DIR = Path(__file__).resolve().parent.parent.parent

# Load environment variables from `.env` if present (OS environment takes precedence)
env = environ.Env()
ENV_FILE = BASE_DIR / ".env"
if ENV_FILE.is_file():
    environ.Env.read_env(ENV_FILE)

# Core security & runtime defaults (overridden per environment)
SECRET_KEY = env(
    "SECRET_KEY",
    default="django-insecure-arenahub-development-key-change-in-production",
)
DEBUG = False
ALLOWED_HOSTS: list[str] = env.list("ALLOWED_HOSTS", default=[])
CSRF_TRUSTED_ORIGINS: list[str] = env.list("CSRF_TRUSTED_ORIGINS", default=[])

# Application definition
DJANGO_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
]

THIRD_PARTY_APPS = [
    "django_htmx",
    "cloudinary_storage",
    "cloudinary",
]

LOCAL_APPS = [
    "apps.core",
    "apps.accounts",
    "apps.organizations",
    "apps.games",
    "apps.teams",
    "apps.tournaments",
    "apps.registrations",
    "apps.matches",
    "apps.scoring",
    "apps.notifications",
    "apps.analytics",
]

INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "apps.accounts.middleware.SuspensionMiddleware",
    "django_htmx.middleware.HtmxMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "apps.core.context_processors.unread_notifications_count",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

# Custom user model (must be set before initial migrations)
AUTH_USER_MODEL = "accounts.User"

# Authentication backend rejecting suspended accounts
AUTHENTICATION_BACKENDS = [
    "apps.accounts.backends.ActiveUserBackend",
]

# Email verification tokens (signed, time-limited)
EMAIL_VERIFICATION_SALT = env(
    "EMAIL_VERIFICATION_SALT",
    default="arenahub.email.verification.v1",
)
EMAIL_VERIFICATION_MAX_AGE = 60 * 60 * 24 * 3  # 3 days

# Default database: SQLite for local development (overridden in production.py)
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]

# Authentication redirects
LOGIN_URL = "/accounts/login/"
LOGIN_REDIRECT_URL = "/accounts/dashboard/"
LOGOUT_REDIRECT_URL = "/"

# Session hardening
SESSION_COOKIE_AGE = 60 * 60 * 24 * 14  # 14 days
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_HTTPONLY = True

# Internationalization
LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

# Static files (CSS, JavaScript, Images)
STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"

# Media files (local dev default; Cloudinary configured in production.py)
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage",
    },
}

# Default primary key field type
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Basic security header
X_FRAME_OPTIONS = "DENY"

# Email configuration (console backend by default for local dev)
DEFAULT_FROM_EMAIL = env(
    "DEFAULT_FROM_EMAIL",
    default="ArenaHub <noreply@arenahub.local>",
)
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

# Logging configuration
LOG_LEVEL = env("DJANGO_LOG_LEVEL", default="INFO")
FILE_LOGGING_ENABLED = env.bool("DJANGO_FILE_LOGGING", default=False)
LOGS_DIR = BASE_DIR / "logs"

LOGGING_HANDLERS = {
    "console": {
        "class": "logging.StreamHandler",
        "formatter": "simple",
    },
}

ACTIVE_HANDLERS = ["console"]

if FILE_LOGGING_ENABLED:
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    LOGGING_HANDLERS["file"] = {
        "class": "logging.handlers.RotatingFileHandler",
        "filename": LOGS_DIR / "arenahub.log",
        "maxBytes": 5 * 1024 * 1024,  # 5 MB
        "backupCount": 3,
        "formatter": "verbose",
        "encoding": "utf-8",
    }
    ACTIVE_HANDLERS.append("file")

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": "[{asctime}] {levelname} {name} ({module}:{lineno}): {message}",
            "style": "{",
        },
        "simple": {
            "format": "[{levelname}] {name}: {message}",
            "style": "{",
        },
    },
    "handlers": LOGGING_HANDLERS,
    "root": {
        "handlers": ACTIVE_HANDLERS,
        "level": "WARNING",
    },
    "loggers": {
        "django": {
            "handlers": ACTIVE_HANDLERS,
            "level": LOG_LEVEL,
            "propagate": False,
        },
        "django.request": {
            "handlers": ACTIVE_HANDLERS,
            "level": "WARNING",
            "propagate": False,
        },
        "django.security": {
            "handlers": ACTIVE_HANDLERS,
            "level": "WARNING",
            "propagate": False,
        },
        "apps": {
            "handlers": ACTIVE_HANDLERS,
            "level": LOG_LEVEL,
            "propagate": False,
        },
    },
}
