"""Core platform views: public pages, health check, and error handlers."""

import logging

from django.contrib import messages
from django.db import connection
from django.http import HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.template import engines
from django.views import View
from django.views.generic import TemplateView

from apps.core import preview_data
from apps.core.forms import ContactForm

logger = logging.getLogger("apps.core")


class HomeView(TemplateView):
    """Public homepage: hero, featured & upcoming tournaments, games, organizations, CTAs."""

    template_name = "core/home.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        tournaments = preview_data.get_tournaments()
        games = preview_data.get_games()
        organizations = preview_data.get_organizations()

        featured = [t for t in tournaments if t["is_featured"]]
        upcoming = [t for t in tournaments if t["status"] == "upcoming"]
        active = [t for t in tournaments if t["status"] in ("upcoming", "ongoing")]

        context.update(
            {
                "page_title": "ArenaHub — Multi-Game Esports Tournament Platform",
                "hero_tournament": featured[0] if featured else None,
                "featured_tournaments": featured[:3],
                "upcoming_tournaments": upcoming[:6],
                "games": games,
                "featured_organizations": [o for o in organizations if o["is_verified"]][:6],
                "platform_stats": {
                    "active_events": len(active),
                    "combined_prize_pool": f"${sum(t['prize_pool_value'] for t in active):,}",
                    "registered_teams": sum(t["registered_teams"] for t in active),
                    "supported_games": len(games),
                },
            }
        )
        return context


def about_view(request):
    """Public About page describing the platform mission and operating principles."""
    tournaments = preview_data.get_tournaments()
    games = preview_data.get_games()
    organizations = preview_data.get_organizations()
    active = [t for t in tournaments if t["status"] in ("upcoming", "ongoing")]

    context = {
        "page_title": "About ArenaHub | Esports Tournament Platform",
        "platform_stats": {
            "active_events": len(active),
            "total_events": len(tournaments),
            "supported_games": len(games),
            "verified_organizations": sum(1 for o in organizations if o["is_verified"]),
        },
    }
    return render(request, "core/about.html", context)


def contact_view(request):
    """Public Contact page with a validated inquiry form (logged until email backend ships)."""
    if request.method == "POST":
        form = ContactForm(request.POST)
        if form.is_valid():
            cleaned = form.cleaned_data
            logger.info(
                "Contact inquiry submitted: name=%r email=%r category=%s subject=%r",
                cleaned["name"],
                cleaned["email"],
                cleaned["category"],
                cleaned["subject"],
            )
            messages.success(
                request,
                "Thanks for reaching out! Our support team will reply within one business day.",
            )
            return redirect("core:contact")
        messages.error(request, "Please correct the highlighted fields and try again.")
    else:
        form = ContactForm()

    return render(
        request,
        "core/contact.html",
        {"form": form, "page_title": "Contact & Support | ArenaHub"},
    )


def privacy_view(request):
    """Public Privacy Policy page."""
    return render(
        request,
        "core/privacy.html",
        {"page_title": "Privacy Policy | ArenaHub"},
    )


def terms_view(request):
    """Public Terms & Conditions page."""
    return render(
        request,
        "core/terms.html",
        {"page_title": "Terms & Conditions | ArenaHub"},
    )


class HealthCheckView(View):
    """Lightweight readiness probe verifying application and database health."""

    def get(self, request, *args, **kwargs):
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
        except Exception:
            logger.exception("Health check database probe failed.")
            return JsonResponse(
                {
                    "status": "degraded",
                    "service": "arenahub",
                    "database": "error",
                },
                status=503,
            )

        return JsonResponse(
            {
                "status": "ok",
                "service": "arenahub",
                "database": "ok",
            },
            status=200,
        )


def _render_error_page(template_name: str, status_code: int) -> HttpResponse:
    """Render a standalone error template without relying on DB context processors."""
    engine = engines["django"]
    template = engine.get_template(template_name)
    return HttpResponse(template.render({}), status=status_code)


def error_400(request, exception=None):
    """Custom HTTP 400 Bad Request handler."""
    logger.warning("HTTP 400 Bad Request at %s", getattr(request, "path", "unknown"))
    return _render_error_page("errors/400.html", status_code=400)


def error_403(request, exception=None):
    """Custom HTTP 403 Forbidden handler."""
    logger.warning("HTTP 403 Forbidden at %s", getattr(request, "path", "unknown"))
    return _render_error_page("errors/403.html", status_code=403)


def error_404(request, exception=None):
    """Custom HTTP 404 Not Found handler."""
    logger.info("HTTP 404 Not Found at %s", getattr(request, "path", "unknown"))
    return _render_error_page("errors/404.html", status_code=404)


def error_500(request):
    """Custom HTTP 500 Internal Server Error handler."""
    logger.error("HTTP 500 Internal Server Error at %s", getattr(request, "path", "unknown"))
    return _render_error_page("errors/500.html", status_code=500)
