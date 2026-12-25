"""Analytics and audit log models for ArenaHub."""

from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class AuditLog(models.Model):
    """Audit log tracking manual edits to match results/scores and other admin actions."""

    class ActionType(models.TextChoices):
        MATCH_RESULT_UPDATE = "match_result_update", _("Match result update")
        MATCH_SCORE_UPDATE = "match_score_update", _("Match score update")
        TOURNAMENT_EDIT = "tournament_edit", _("Tournament edit")
        TEAM_EDIT = "team_edit", _("Team edit")
        USER_ROLE_CHANGE = "user_role_change", _("User role change")
        SETTINGS_CHANGE = "settings_change", _("Settings change")

    class TargetType(models.TextChoices):
        MATCH = "match", _("Match")
        MATCH_RESULT = "match_result", _("Match Result")
        TOURNAMENT = "tournament", _("Tournament")
        TEAM = "team", _("Team")
        USER = "user", _("User")

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audit_actions",
        verbose_name=_("actor"),
    )
    action = models.CharField(
        _("action"),
        max_length=30,
        choices=ActionType.choices,
    )
    target_type = models.CharField(
        _("target type"),
        max_length=20,
        choices=TargetType.choices,
    )
    target_id = models.PositiveIntegerField(_("target ID"))
    target_repr = models.CharField(_("target representation"), max_length=200)

    # Old and new values (stored as JSON-friendly text)
    old_values = models.TextField(_("old values"), blank=True)
    new_values = models.TextField(_("new values"), blank=True)

    timestamp = models.DateTimeField(_("timestamp"), default=timezone.now)
    ip_address = models.GenericIPAddressField(_("IP address"), blank=True, null=True)
    user_agent = models.TextField(_("user agent"), blank=True)

    class Meta:
        verbose_name = _("audit log")
        verbose_name_plural = _("audit logs")
        ordering = ["-timestamp"]

    def __str__(self):
        return f"{self.get_action_display()} - {self.target_repr} by {self.actor.username if self.actor else 'system'} ({self.timestamp})"


class DashboardKPI(models.Model):
    """KPI metrics for organizer dashboard, updated periodically."""

    date = models.DateField(_("date"))
    total_tournaments = models.PositiveIntegerField(_("total tournaments"), default=0)
    pending_registrations = models.PositiveIntegerField(
        _("pending registrations"), default=0
    )
    approved_registrations = models.PositiveIntegerField(
        _("approved registrations"), default=0
    )
    completed_matches = models.PositiveIntegerField(_("completed matches"), default=0)
    upcoming_matches = models.PositiveIntegerField(_("upcoming matches"), default=0)
    total_kills_logged = models.PositiveIntegerField(_("total kills logged"), default=0)
    total_registrations = models.PositiveIntegerField(_("total registrations"), default=0)
    created_at = models.DateTimeField(_("created at"), auto_now_add=True)
    updated_at = models.DateTimeField(_("updated at"), auto_now=True)

    class Meta:
        verbose_name = _("dashboard KPI")
        verbose_name_plural = _("dashboard KPIs")
        unique_together = [["date"]]
        ordering = ["-date"]

    def __str__(self):
        return f"KPI {self.date}: {self.total_tournaments} tournaments, {self.completed_matches} matches"