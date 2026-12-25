"""URL routing for the teams application."""

from django.urls import path

from . import views

app_name = "teams"

urlpatterns = [
    path("", views.my_teams_view, name="my"),
    path("new/", views.team_create_view, name="create"),
    path("<slug:slug>/", views.team_detail_view, name="detail"),
    path("<slug:slug>/edit/", views.team_edit_view, name="edit"),
    path("<slug:slug>/invite/", views.team_invite_view, name="invite"),
    path("<slug:slug>/invite/<int:pk>/cancel/", views.team_invite_cancel_view, name="invite_cancel"),
    path("<slug:slug>/members/<int:pk>/remove/", views.team_member_remove_view, name="member_remove"),
    path("<slug:slug>/transfer-captain/", views.team_transfer_captain_view, name="transfer_captain"),
    path("<slug:slug>/leave/", views.team_leave_view, name="leave"),
    path("invitations/<int:pk>/respond/", views.team_invite_respond_view, name="invite_respond"),
]
