from django.apps import AppConfig
from django.db.models.signals import post_save

from .signals import (  # noqa: F401 register signals
    registration_status_changed,
    match_result_published,
    notify_lobby_credentials_released,
    notify_tournament_announcement,
    notify_team_invitation,
)


class NotificationsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.notifications"
    verbose_name = "Notifications"
