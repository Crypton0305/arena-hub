"""URL routing for the tournaments application."""

from django.urls import path

from . import views

app_name = "tournaments"

urlpatterns = [
    # Public listing
    path("", views.tournament_list, name="list"),
    path("events/", views.EventsRedirectView.as_view(), name="events"),
    # Game-specific tournament listings - use query param ?game=XXX
    path("pubg-mobile/", views.tournament_list, name="pubg_mobile"),
    path("pubg-pc/", views.tournament_list, name="pubg_pc"),
    path("freefire/", views.tournament_list, name="freefire"),
    # Public detail - must come after game-specific patterns
    path("<slug:slug>/", views.tournament_detail, name="detail"),
    # Admin/organization management
    path("create/", views.tournament_create, name="create"),
    path("<slug:slug>/edit/", views.tournament_edit, name="edit"),
    path("<slug:slug>/publish/", views.tournament_publish, name="publish"),
    path("<slug:slug>/cancel/", views.tournament_cancel, name="cancel"),
    path("<slug:slug>/archive/", views.tournament_archive, name="archive"),
    # Group management
    path("<slug:slug>/groups/", views.group_list, name="group_list"),
    path("<slug:slug>/groups/create/", views.group_create, name="group_create"),
    path("<slug:slug>/groups/<int:group_id>/assign/", views.group_assign_team, name="group_assign"),
    path("<slug:slug>/groups/balance/", views.group_balance_assign, name="group_balance_assign"),
    # Registration
    path("<slug:slug>/register/", views.team_register, name="register"),
    path("<slug:slug>/registrations/", views.my_registrations, name="my_registrations"),
]