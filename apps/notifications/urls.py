"""URL routing for the notifications application."""

from django.urls import path

from apps.notifications.views import (
    inbox,
    mark_as_read,
    mark_all_as_read,
    announcement_list,
    announcement_create,
    announcement_edit,
    announcement_delete,
)

app_name = "notifications"

urlpatterns = [
    # User inbox
    path("", inbox, name="inbox"),
    # Mark notifications as read
    path(
        "mark-as-read/<int:notification_id>/",
        mark_as_read,
        name="mark_as_read",
    ),
    path(
        "mark-all-as-read/",
        mark_all_as_read,
        name="mark_all_as_read",
    ),
    # Tournament announcement board
    path(
        "<str:tournament_slug>/announcements/",
        announcement_list,
        name="announcement_list",
    ),
    path(
        "<str:tournament_slug>/announcements/create/",
        announcement_create,
        name="announcement_create",
    ),
    path(
        "<str:tournament_slug>/announcements/<int:notification_id>/edit/",
        announcement_edit,
        name="announcement_edit",
    ),
    path(
        "<str:tournament_slug>/announcements/<int:notification_id>/delete/",
        announcement_delete,
        name="announcement_delete",
    ),
]