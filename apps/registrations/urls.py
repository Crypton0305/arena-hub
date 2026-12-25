"""URL routing for the registrations application."""

from django.urls import path

from . import views

app_name = "registrations"

urlpatterns = [
    path("register/<slug:slug>/", views.register_team_view, name="register"),
    path("registered/<slug:slug>/", views.registered_view, name="registered"),
]
