# ArenaHub

**ArenaHub** is a public multi-game esports tournament management platform built with Python and Django. It uses server-rendered HTML5, Bootstrap 5, HTMX, and Chart.js, with SQLite for local development and PostgreSQL + Cloudinary for production.

> **Current Phase:** Project Foundation — modular architecture, custom user model, environment-driven settings, reusable base templates, static/media configuration, logging, error handling, and core health checks. Tournament domain business logic will be built on top of this foundation in subsequent phases.

---

## Technology Stack

| Layer | Technology |
|---|---|
| Language & Web Framework | Python 3.10+, Django 5.2 LTS |
| Frontend | HTML5, CSS3, Bootstrap 5, Bootstrap Icons, Vanilla JavaScript |
| Dynamic Interactions | HTMX (`django-htmx`) |
| Charts & Analytics | Chart.js |
| Database (Dev / Prod) | SQLite (local dev) / PostgreSQL via `psycopg` (prod) |
| Media Storage (Dev / Prod) | Local filesystem (dev) / Cloudinary (`django-cloudinary-storage`, prod) |
| Static Serving (Prod) | WhiteNoise + Gunicorn |

---

## Project Structure

```text
arenahub/
├── apps/
│   ├── accounts/          # Custom User(AbstractUser) model, roles, admin registration
│   ├── core/              # Foundation home page, /health/ probe, custom 400/403/404/500 views
│   ├── games/             # Multi-game catalog (foundation scaffold)
│   ├── matches/           # Matches and brackets (foundation scaffold)
│   ├── notifications/     # User notifications (foundation scaffold)
│   ├── organizations/     # Tournament organizers / orgs (foundation scaffold)
│   ├── registrations/     # Tournament registrations (foundation scaffold)
│   ├── scoring/           # Scoring rules, standings, leaderboards (foundation scaffold)
│   ├── teams/             # Teams and rosters (foundation scaffold)
│   └── tournaments/       # Tournament lifecycle (foundation scaffold)
├── config/
│   ├── settings/
│   │   ├── base.py        # Shared settings, installed apps, logging, static/media defaults
│   │   ├── development.py # Local dev settings (SQLite, DEBUG=True, console email)
│   │   └── production.py  # Prod settings (PostgreSQL, Cloudinary, WhiteNoise, HTTPS security)
│   ├── asgi.py
│   ├── urls.py            # Centralized URL routing and custom error handlers
│   └── wsgi.py
├── logs/                  # Optional rotating file logs (DJANGO_FILE_LOGGING=True)
├── media/                 # Local user-uploaded media (dev only)
├── static/
│   ├── css/main.css
│   ├── images/
│   └── js/main.js
├── templates/
│   ├── base.html          # Master layout (Bootstrap 5, HTMX, Chart.js)
│   ├── base_auth.html     # Centered card layout for authentication flows
│   ├── base_dashboard.html# Responsive sidebar layout for role dashboards
│   ├── core/home.html
│   ├── errors/            # Standalone 400, 403, 404, 500 pages
│   ├── partials/          # navbar, sidebar, messages, pagination, footer
│   ├── roles/             # Role-specific template folders (public, player, organizer, admin)
│   └── <app>/             # App-specific template folders for all 10 apps
├── .env.example
├── .gitignore
├── manage.py
├── README.md
└── requirements.txt
```

---

## Local Development Setup

### Prerequisites

- Python **3.10+**
- `pip` and `venv`
- Git (optional)

### 1. Create and Activate a Virtual Environment

**Windows (Git Bash):**
```bash
python -m venv .venv
source .venv/Scripts/activate
```

**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Install Dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 3. Configure Environment Variables

Copy `.env.example` to `.env`:

**macOS / Linux / Git Bash:**
```bash
cp .env.example .env
```

**Windows (PowerShell):**
```powershell
Copy-Item .env.example .env
```

For local development, the default values in `.env.example` work out of the box with SQLite (`DJANGO_SETTINGS_MODULE=config.settings.development`).

### 4. Run Migrations

```bash
python manage.py makemigrations
python manage.py migrate
```

### 5. Create an Admin Superuser (Optional)

```bash
python manage.py createsuperuser
```

### 6. Run System Checks & Tests

```bash
python manage.py check
python manage.py test
```

### 7. Start the Development Server

```bash
python manage.py runserver
```

Available endpoints after startup:
- Home page: `http://127.0.0.1:8000/`
- Health check JSON: `http://127.0.0.1:8000/health/`
- Django Admin: `http://127.0.0.1:8000/admin/`

---

## Centralized URL Map

| Prefix | Included App | Namespace |
|---|---|---|
| `/` | `apps.core.urls` | `core` |
| `/accounts/` | `apps.accounts.urls` | `accounts` |
| `/organizations/` | `apps.organizations.urls` | `organizations` |
| `/games/` | `apps.games.urls` | `games` |
| `/teams/` | `apps.teams.urls` | `teams` |
| `/tournaments/` | `apps.tournaments.urls` | `tournaments` |
| `/registrations/` | `apps.registrations.urls` | `registrations` |
| `/matches/` | `apps.matches.urls` | `matches` |
| `/scoring/` | `apps.scoring.urls` | `scoring` |
| `/notifications/` | `apps.notifications.urls` | `notifications` |
| `/admin/` | `django.contrib.admin` | `admin` |

---

## Production Deployment Guide

1. **Environment Variables**
   Set `DJANGO_SETTINGS_MODULE=config.settings.production` and configure:
   - `SECRET_KEY`: Strong random 50+ character secret key.
   - `ALLOWED_HOSTS`: Comma-separated production hostnames (e.g. `arenahub.example.com`).
   - `CSRF_TRUSTED_ORIGINS`: Comma-separated HTTPS origins (e.g. `https://arenahub.example.com`).
   - **PostgreSQL**: Set `DATABASE_URL=postgres://user:password@host:5432/arenahub` **or** set `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`, `POSTGRES_PORT`, and `POSTGRES_SSLMODE`.
   - **Cloudinary**: Set `CLOUDINARY_URL=cloudinary://<api_key>:<api_secret>@<cloud_name>` (or individual `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, `CLOUDINARY_API_SECRET`).
   - **Email**: Set `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`, and `DEFAULT_FROM_EMAIL`.

2. **Collect Static Files & Apply Migrations**
   ```bash
   export DJANGO_SETTINGS_MODULE=config.settings.production
   python manage.py check --deploy
   python manage.py migrate
   python manage.py collectstatic --noinput
   ```

3. **Run with Gunicorn**
   ```bash
   gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 3
   ```

4. **Logging & Error Handling**
   - Application logs emit under `django`, `django.request`, `django.security`, and `apps` loggers to stdout/stderr.
   - Set `DJANGO_FILE_LOGGING=True` if you also want rotating file logs written to `logs/arenahub.log` (5 MB max, 3 backups).
   - Custom branded error templates handle `400`, `403`, `404`, and `500` responses cleanly when `DEBUG=False`.
