"""Notification models for ArenaHub."""

from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class Notification(models.Model):
    """In-app notifications for users."""

    class Type(models.TextChoices):
        REGISTRATION = "registration", _("Registration")
        MATCH = "match", _("Match")
        LOBBY = "lobby", _("Lobby")
        RESULT = "result", _("Result")
        ANNOUNCEMENT = "announcement", _("Announcement")
        TEAM_INVITE = "team_invite", _("Team Invite")

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
        verbose_name=_("recipient"),
    )
    type = models.CharField(
        _("type"),
        max_length=20,
        choices=Type.choices,
    )
    title = models.CharField(_("title"), max_length=200)
    message = models.TextField(_("message"))
    link = models.CharField(
        _("link"),
        max_length=500,
        blank=True,
        null=True,
        help_text=_("Optional URL to navigate to when clicked"),
    )
    is_read = models.BooleanField(
        _("is read"),
        default=False,
        db_index=True,
    )
    created_at = models.DateTimeField(_("created at"), default=timezone.now)

    class Meta:
        verbose_name = _("notification")
        verbose_name_plural = _("notifications")
        ordering = ["-created_at"]

        indexes = [
            models.Index(fields=["recipient", "is_read"]),
            models.Index(fields=["recipient", "type"]),
            models.Index(fields=["-created_at"]),
        ]

    def __str__(self):
        return f"{self.get_type_display()} - {self.recipient.username} ({self.title})"

    @property
    def is_unread(self):
        return not self.is_read