"""Public game catalog views: supported games listing and per-game tournament pages."""

import logging

from django.http import Http404
from django.shortcuts import render

from apps.core import preview_data

logger = logging.getLogger("apps.games")

STATUS_FILTERS = ("upcoming", "ongoing", "completed")


def game_list(request):
    """Supported games directory with active event counts."""
    games = preview_data.get_games()
    tournaments = preview_data.get_tournaments()

    enriched = []
    for game in games:
        game_events = [t for t in tournaments if t["game_slug"] == game["slug"]]
        enriched.append(
            {
                **game,
                "total_events_count": len(game_events),
                "upcoming_count": sum(1 for t in game_events if t["status"] == "upcoming"),
                "ongoing_count": sum(1 for t in game_events if t["status"] == "ongoing"),
            }
        )

    return render(
        request,
        "games/list.html",
        {
            "page_title": "Games — Supported Esports Titles | ArenaHub",
            "games": enriched,
        },
    )


def game_detail(request, slug):
    """Game details page with game-specific tournament listings and status filters."""
    game = preview_data.get_game_by_slug(slug)
    if game is None:
        raise Http404(f"No game found matching slug {slug!r}.")

    tournaments = preview_data.get_tournaments_for_game(slug)
    status_counts = {
        "": len(tournaments),
        "upcoming": sum(1 for t in tournaments if t["status"] == "upcoming"),
        "ongoing": sum(1 for t in tournaments if t["status"] == "ongoing"),
        "completed": sum(1 for t in tournaments if t["status"] == "completed"),
    }

    status = request.GET.get("status", "")
    if status not in STATUS_FILTERS:
        status = ""
    filtered = tournaments if not status else [t for t in tournaments if t["status"] == status]

    return render(
        request,
        "games/detail.html",
        {
            "page_title": f"{game['name']} Tournaments | ArenaHub",
            "game": game,
            "tournaments": filtered,
            "status_counts": status_counts,
            "active_status": status,
            "registered_teams": sum(t["registered_teams"] for t in tournaments),
        },
    )
