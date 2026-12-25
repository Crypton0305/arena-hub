"""URL routing for the matches application."""
from django.urls import path

from apps.matches.views import (
    match_cancel,
    match_detail,
    match_list,
    standings_view,
    standings_htmx,
)

app_name = "matches"

urlpatterns = [
    # Match list / schedule for a tournament
    path(
        "<str:tournament_slug>/",
        match_list,
        name="match_list",
    ),
    # Match detail and result entry
    path(
        "<str:tournament_slug>/<int:match_id>/",
        match_detail,
        name="match_detail",
    ),
    # Standings/leaderboard view
    path(
        "<str:tournament_slug>/standings/",
        standings_view,
        name="standings",
    ),
    # HTMX endpoint for standings tab switching
    path(
        "<str:tournament_slug>/standings/<str:group_name>/",
        standings_htmx,
        name="standings_group",
    ),
    # Cancel a match
    path(
        "<str:tournament_slug>/<int:match_id>/cancel/",
        match_cancel,
        name="match_cancel",
    ),
]