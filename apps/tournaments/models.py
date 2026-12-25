"""Tournament and group models for ArenaHub."""

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import validate_slug
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


def tournament_path(instance, filename):
    """Upload path for tournament banner/images."""
    return f"tournaments/{instance.slug}/{filename}"


GAME_SIZE_MAP = {
    "ea-fc-25": 1,  # 1v1
    "rocket-league": 3,  # 3v3
    "valorant": 5,
    "cs2": 5,
    "dota-2": 5,
    "league-of-legends": 5,
    "pubg_mobile": 4,  # 4v4 squads
    "pubg_pc": 4,      # 4v4 squads
    "freefire": 4,     # 4v4 squads
}


GAMES_MAP_REVERSE = {
    "ea-fc-25": "EA Sports FC 25",
    "rocket-league": "Rocket League",
    "valorant": "Valorant",
    "cs2": "Counter-Strike 2",
    "dota-2": "Dota 2",
    "league-of-legends": "League of Legends",
    "pubg_mobile": "PUBG Mobile",
    "pubg_pc": "PUBG PC",
    "freefire": "Free Fire",
}


class Tournament(models.Model):
    """A tournament manageable by organization staff."""

    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        OPEN = "open", _("Open for Registration")
        ONGOING = "ongoing", _("Ongoing")
        COMPLETED = "completed", _("Completed")
        CANCELLED = "cancelled", _("Cancelled")

    class Format(models.TextChoices):
        SINGLE_ELIMINATION = "single_elimination", _("Single Elimination")
        DOUBLE_ELIMINATION = "double_elimination", _("Double Elimination")
        SWISS = "swiss", _("Swiss System")
        ROUND_ROBIN = "round_robin", _("Round Robin")
        CUSTOM = "custom", _("Custom")

    title = models.CharField(_("title"), max_length=200)
    slug = models.SlugField(_("slug"), max_length=200, unique=True, validators=[validate_slug])
    game_slug = models.CharField(_("game"), max_length=50)
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        verbose_name=_("organization"),
    )
    description = models.TextField(_("description"), blank=True)
    banner = models.ImageField(
        _("banner"),
        upload_to=tournament_path,
        blank=True,
        null=True,
    )
    format = models.CharField(
        _("format"),
        max_length=30,
        choices=Format.choices,
        default=Format.SINGLE_ELIMINATION,
    )
    team_size = models.PositiveSmallIntegerField(
        _("team size"),
        help_text=_("Number of players per team (1 for solo, 5 for 5v5, etc.)"),
    )
    max_teams = models.PositiveSmallIntegerField(
        _("maximum teams"),
        help_text=_("Maximum number of teams allowed in the tournament"),
    )
    prize_pool = models.CharField(_("prize pool"), max_length=100, blank=True)
    entry_fee = models.CharField(_("entry fee"), max_length=50, blank=True)
    rules_text = models.TextField(_("rules"), blank=True)
    registration_deadline = models.DateTimeField(_("registration deadline"))
    start_date = models.DateTimeField(_("start date"))
    end_date = models.DateTimeField(_("end date"))
    status = models.CharField(
        _("status"),
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="created_tournaments",
    )
    created_at = models.DateTimeField(_("created at"), auto_now_add=True)
    updated_at = models.DateTimeField(_("updated at"), auto_now=True)

    class Meta:
        verbose_name = _("tournament")
        verbose_name_plural = _("tournaments")
        ordering = ["-created_at"]

    def __str__(self):
        return self.title

    @property
    def is_open(self):
        return self.status == self.Status.OPEN

    @property
    def is_draft(self):
        return self.status == Status.DRAFT

    @property
    def is_ongoing(self):
        return self.status == self.Status.ONGOING

    @property
    def is_completed(self):
        return self.status == self.Status.COMPLETED

    @property
    def is_cancelled(self):
        return self.status == self.Status.CANCELLED

    @property
    def game_display_name(self):
        return self.game_name

    @property
    def game_name(self):
        """Return the human-readable game name from known slugs."""
        from apps.tournaments.models import GAMES_MAP_REVERSE
        return GAMES_MAP_REVERSE.get(self.game_slug, self.game_slug.title())

    @property
    def organizer(self):
        return self.organization.name if self.organization else "No organization"

    def clean(self):
        """Validate tournament dates and business rules."""
        from apps.teams.rules import get_game_rules

        # Date ordering
        if self.start_date and self.end_date and self.start_date > self.end_date:
            raise ValidationError("Start date must be before end date.")

        if self.registration_deadline and self.start_date and self.registration_deadline > self.start_date:
            raise ValidationError("Registration deadline must be before tournament start.")

        # Team size must match game's default or be explicitly set
        rules = get_game_rules(self.game_slug) if self.game_slug else {}
        expected_size = rules.get("roster_size")
        if expected_size and self.team_size != expected_size:
            pass  # Allow custom team sizes

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class TournamentGroup(models.Model):
    """A group within a tournament (e.g., Group A, Group B) for stage management."""

    class AssignmentMethod(models.TextChoices):
        MANUAL = "manual", _("Manual Assignment")
        BALANCED = "balanced", _("Balanced Auto-Assignment")
        SEEDED = "seeded", _("Seeded Assignment")

    tournament = models.ForeignKey(
        Tournament,
        on_delete=models.CASCADE,
        related_name="groups",
        verbose_name=_("tournament"),
    )
    name = models.CharField(_("group name"), max_length=50)
    max_teams = models.PositiveSmallIntegerField(
        _("maximum teams in group"),
        help_text=_("Maximum number of teams that can be assigned to this group"),
    )
    assignment_method = models.CharField(
        _("assignment method"),
        max_length=20,
        choices=AssignmentMethod.choices,
        default=AssignmentMethod.MANUAL,
    )
    order = models.PositiveSmallIntegerField(
        _("group order"),
        default=0,
        help_text=_("Determines the order groups are displayed (A=1, B=2, etc.)"),
    )
    created_at = models.DateTimeField(_("created at"), auto_now_add=True)

    class Meta:
        verbose_name = _("tournament group")
        verbose_name_plural = _("tournament groups")
        ordering = ["order", "name"]
        unique_together = ("tournament", "name")

    def __str__(self):
        return f"{self.tournament.title} — {self.name}"

    @property
    def assigned_teams_count(self):
        # Count teams registered and assigned to this group
        from apps.registrations.models import Registration
        return self.registration_set.filter(
            status=Registration.Status.ACCEPTED
        ).count()

    @property
    def is_full(self):
        return self.assigned_teams_count >= self.max_teams

    @property
    def remaining_slots(self):
        return max(self.max_teams - self.assigned_teams_count, 0)


class TournamentGroupHistory(models.Model):
    """History log for group assignments and tournament state changes."""

    class EventType(models.TextChoices):
        TEAM_ASSIGNED = "team_assigned", _("Team assigned to group")
        STATUS_CHANGED = "status_changed", _("Tournament status changed")
        TOURNAMENT_CREATED = "tournament_created", _("Tournament created")

    tournament = models.ForeignKey(
        Tournament,
        on_delete=models.CASCADE,
        related_name="group_history",
        verbose_name=_("tournament"),
    )
    group = models.ForeignKey(
        TournamentGroup,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="history_entries",
        verbose_name=_("group"),
    )
    team = models.ForeignKey(
        "teams.Team",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="group_assignments",
        verbose_name=_("team"),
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
        related_name="tournament_group_actions",
        verbose_name=_("actor"),
    )
    description = models.TextField(_("description"), blank=True)
    occurred_at = models.DateTimeField(_("occurred at"), auto_now_add=True)

    class Meta:
        verbose_name = _("tournament group history")
        verbose_name_plural = _("tournament group histories")
        ordering = ["-occurred_at"]

    def __str__(self):
        return f"{self.get_event_type_display()} — {self.tournament.title}"
