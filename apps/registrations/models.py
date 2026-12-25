"""Tournament registration models."""

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class Registration(models.Model):
    """A team's registration for a tournament."""

    class Status(models.TextChoices):
        PENDING = "pending", _("Pending")
        ACCEPTED = "accepted", _("Accepted")
        REJECTED = "rejected", _("Rejected")
        WITHDRAWN = "withdrawn", _("Withdrawn")

    team = models.ForeignKey(
        "teams.Team",
        on_delete=models.CASCADE,
        related_name="tournament_registrations",
        verbose_name=_("team"),
    )
    tournament = models.ForeignKey(
        "tournaments.Tournament",
        on_delete=models.CASCADE,
        related_name="registrations",
        verbose_name=_("tournament"),
    )
    group = models.ForeignKey(
        "tournaments.TournamentGroup",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="registrations",
        verbose_name=_("group"),
    )
    status = models.CharField(
        _("status"),
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )
    registered_at = models.DateTimeField(_("registered at"), auto_now_add=True)
    registered_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="registered_teams",
        verbose_name=_("registered by"),
    )
    reviewed_at = models.DateTimeField(_("reviewed at"), null=True, blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_registrations",
        verbose_name=_("reviewed by"),
    )
    rejection_reason = models.TextField(_("rejection reason"), blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["team", "tournament"],
                name="uniq_team_tournament_registration",
            )
        ]
        verbose_name = _("tournament registration")
        verbose_name_plural = _("tournament registrations")
        ordering = ["-registered_at"]

    def __str__(self):
        return f"{self.team.name} → {self.tournament.title} ({self.get_status_display()})"

    @property
    def is_pending(self):
        return self.status == self.Status.PENDING

    @property
    def is_accepted(self):
        return self.status == self.Status.ACCEPTED


class RegistrationHistory(models.Model):
    """Append-only history log for registration workflow events."""

    class EventType(models.TextChoices):
        SUBMITTED = "submitted", _("Submitted")
        APPROVED = "approved", _("Approved")
        REJECTED = "rejected", _("Rejected")
        WITHDRAWN = "withdrawn", _("Withdrawn")
        GROUP_ASSIGNED = "group_assigned", _("Group assigned")

    registration = models.ForeignKey(
        Registration,
        on_delete=models.CASCADE,
        related_name="history",
        verbose_name=_("registration"),
    )
    event_type = models.CharField(
        _("event type"),
        max_length=20,
        choices=EventType.choices,
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="registration_actions",
        verbose_name=_("actor"),
    )
    description = models.TextField(_("description"), blank=True)
    occurred_at = models.DateTimeField(_("occurred at"), auto_now_add=True)

    class Meta:
        verbose_name = _("registration history")
        verbose_name_plural = _("registration histories")
        ordering = ["-occurred_at"]
