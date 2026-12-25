"""Match and bracket models for ArenaHub."""
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


def match_result_path(instance, filename):
    """Upload path for match result images/proof."""
    return f"matches/{instance.tournament.slug}/{instance.round}/{filename}"


class Match(models.Model):
    """A single match within a tournament group."""

    class Status(models.TextChoices):
        SCHEDULED = "scheduled", _("Scheduled")
        IN_PROGRESS = "in_progress", _("In Progress")
        COMPLETED = "completed", _("Completed")
        CANCELLED = "cancelled", _("Cancelled")

    class RoundType(models.TextChoices):
        GROUP_STAGE = "group_stage", _("Group Stage")
        KNOCKOUT = "knockout", _("Knockout")
        FINALS = "finals", _("Finals")
        GRAND_FINAL = "grand_final", _("Grand Final")

    tournament = models.ForeignKey(
        "tournaments.Tournament",
        on_delete=models.CASCADE,
        related_name="matches",
        verbose_name=_("tournament"),
    )
    group = models.ForeignKey(
        "tournaments.TournamentGroup",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="matches",
        verbose_name=_("group"),
    )
    round_type = models.CharField(
        _("round type"),
        max_length=20,
        choices=RoundType.choices,
        default=RoundType.GROUP_STAGE,
    )
    round_number = models.PositiveSmallIntegerField(
        _("round number"),
        default=1,
    )
    match_number = models.PositiveSmallIntegerField(
        _("match number"),
        default=1,
    )
    team_a = models.ForeignKey(
        "teams.Team",
        on_delete=models.CASCADE,
        related_name="match_a",
        verbose_name=_("team A"),
    )
    team_b = models.ForeignKey(
        "teams.Team",
        on_delete=models.CASCADE,
        related_name="match_b",
        verbose_name=_("team B"),
    )
    # Lobby credentials – visible only to authorized users
    lobby_url = models.URLField(_("lobby URL"), blank=True, null=True)
    lobby_password = models.CharField(_("lobby password"), max_length=128, blank=True, null=True)
    credentials_visible = models.BooleanField(_("credentials visible"), default=False, help_text=_("If true, team members/captains can view lobby credentials"))
    status = models.CharField(
        _("status"),
        max_length=20,
        choices=Status.choices,
        default=Status.SCHEDULED,
    )
    started_at = models.DateTimeField(_("started at"), null=True, blank=True)
    completed_at = models.DateTimeField(_("completed at"), null=True, blank=True)
    created_at = models.DateTimeField(_("created at"), auto_now_add=True)
    check_in_window_minutes = models.PositiveSmallIntegerField(
        _("check-in window minutes"),
        default=30,
        help_text=_("Minutes before match start when check-in opens"),
    )
    check_in_deadline = models.DateTimeField(
 _("check-in deadline"),
        null=True,
        blank=True,
    )

    class Meta:
        verbose_name = _("match")
        verbose_name_plural = _("matches")
        ordering = ["tournament", "group", "round_number", "match_number"]
        unique_together = [
            "tournament", "group", "round_type", "round_number", "match_number"
        ]

        indexes = [
            models.Index(fields=["tournament", "status"]),
            models.Index(fields=["tournament", "group"]),
            models.Index(fields=["tournament", "started_at"]),
            models.Index(fields=["group", "status"]),
        ]

    def __str__(self):
        return f"{self.tournament.title} - {self.group} Match {self.match_number}" if self.group else f"{self.tournament.title} Match {self.match_number}"

    @property
    def is_scheduled(self):
        return self.status == self.Status.SCHEDULED

    @property
    def is_completed(self):
        return self.status == self.Status.COMPLETED

    @property
    def is_cancelled(self):
        return self.status == self.Status.CANCELLED

    def check_in_open(self, team, current_time=None):
        """Check if a team can check in for this match."""
        if current_time is None:
            from django.utils import timezone
            current_time = timezone.now()

        # Check if match is scheduled
        if not self.is_scheduled:
            return False

        # Check if current time is within check-in window
        # Check-in opens: current_time >= (start_time - check_in_window_minutes)
        # Check-in closes: current_time >= check_in_deadline (start_time - 0 minutes)
        # Actually: check-in window is from (start_time - check_in_window_minutes) to start_time
        if self.started_at:
            window_opens = self.started_at - timezone.timedelta(
                minutes=self.check_in_window_minutes
            )
            window_closes = self.started_at

            return window_opens <= current_time < window_closes
        else:
            # No start time set yet - check-in not available
            return False

    def can_team_check_in(self, team, current_time=None):
        """Check if a specific team is allowed to check in, and if so, perform the check-in."""
        if not self.check_in_open(team, current_time):
            return False, "Check-in window is not open for this match."

        # Check for duplicate check-in
        from apps.matches.models import TeamCheckIn
        if TeamCheckIn.objects.filter(
            match=self,
            team=team,
            checked_in_at__isnull=False,
        ).exists():
            return False, "This team has already checked in for this match."

        # Perform the check-in
        from django.utils import timezone
        check_in_time = current_time or timezone.now()

        # Create or update check-in record
        check_in, created = TeamCheckIn.objects.get_or_create(
            match=self,
            team=team,
            defaults={
                "checked_in_at": check_in_time,
                "checked_in_by": team.captain,
            },
        )

        if not created:
            # Update existing check-in time
            check_in.checked_in_at = check_in_time
            check_in.checked_in_by = team.captain
            check_in.save()

        return True, f"Successfully checked in {team.name} for match {self.match_number}."

    def get_check_in_status(self, team, current_time=None):
        """Get the check-in status for a team."""
        if not self.started_at:
            return "No start time set"

        from django.utils import timezone
        if current_time is None:
            current_time = timezone.now()

        window_opens = self.started_at - timezone.timedelta(
            minutes=self.check_in_window_minutes
        )
        window_closes = self.started_at

        if window_opens <= current_time < window_closes:
            # Check if already checked in
            from apps.matches.models import TeamCheckIn
            if TeamCheckIn.objects.filter(match=self, team=team, checked_in_at__isnull=False).exists():
                return f"Checked in at {TeamCheckIn.objects.get(match=self, team=team, checked_in_at__isnull=False).checked_in_at}"
            return f"Check-in open until {window_closes.strftime('%H:%M')}"
        elif current_time >= window_closes:
            return f"Check-in closed at {window_closes.strftime('%H:%M')}"
        else:
            return f"Check-in opens at {window_opens.strftime('%H:%M')}"


class TeamCheckIn(models.Model):
    """Check-in record for teams participating in matches."""

    class Status(models.TextChoices):
        CHECKED_IN = "checked_in", _("Checked In")
        MISSED = "missed", _("Missed Match")

    match = models.ForeignKey(
        "matches.Match",
        on_delete=models.CASCADE,
        related_name="check_ins",
        verbose_name=_("match"),
    )
    team = models.ForeignKey(
        "teams.Team",
        on_delete=models.CASCADE,
        related_name="check_ins",
        verbose_name=_("team"),
    )
    checked_in_at = models.DateTimeField(_("checked in at"), null=True, blank=True)
    checked_in_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="team_check_ins",
        verbose_name=_("checked in by"),
    )
    status = models.CharField(
        _("status"),
        max_length=20,
        choices=Status.choices,
        default=Status.CHECKED_IN,
    )

    class Meta:
        verbose_name = _("team check-in")
        verbose_name_plural = _("team check-ins")
        unique_together = [["match", "team"]]

    def __str__(self):
        return f"{self.team.name} checked in for {self.match}"


class MatchResult(models.Model):
    """Result of a completed match with scoring and tie-breaker data."""

    class PlacementChoices(models.IntegerChoices):
        FIRST = 1, _("1st")
        SECOND = 2, _("2nd")
        THIRD = 3, _("3rd")
        FOURTH = 4, _("4th")
        FIFTH = 5, _("5th")
        SIXTH = 6, _("6th")
        SEVENTH = 7, _("7th")
        EIGHTH = 8, _("8th")
        NINTH = 9, _("9th")
        TENTH = 10, _("10th")
        ELEVENTH = 11, _("11th")
        TWELFTH = 12, _("12th")
        THIRTEENTH = 13, _("13th")
        FOURTEENTH = 14, _("14th")
        FIFTEENTH = 15, _("15th")
        SIXTEENTH = 16, _("16th")

    match = models.ForeignKey(
        "matches.Match",
        on_delete=models.CASCADE,
        related_name="results",
        verbose_name=_("match"),
    )
    team = models.ForeignKey(
        "teams.Team",
        on_delete=models.CASCADE,
        related_name="match_results",
        verbose_name=_("team"),
    )
    placement = models.PositiveSmallIntegerField(
        _("placement"),
        choices=PlacementChoices.choices,
    )
    kills = models.PositiveSmallIntegerField(
        _("kills"),
        default=0,
        help_text=_("Number of kills/damage points scored by the team"),
    )
    penalty_points = models.PositiveSmallIntegerField(
        _("penalty points"),
        default=0,
        help_text=_("Penalty points deducted (e.g., rule violations)"),
    )
    bonus_points = models.PositiveSmallIntegerField(
        _("bonus points"),
        default=0,
        help_text=_("Additional bonus points (e.g., MVP, objectives)"),
    )
    computed_placement_points = models.PositiveSmallIntegerField(
        _("computed placement points"),
        default=0,
    )
    computed_total_points = models.PositiveSmallIntegerField(
        _("computed total points"),
        default=0,
    )
    recorded_at = models.DateTimeField(_("recorded at"), auto_now_add=True)

    class Meta:
        verbose_name = _("match result")
        verbose_name_plural = _("match results")
        unique_together = [["match", "team"]]

        indexes = [
            models.Index(fields=["match", "team"]),
            models.Index(fields=["computed_total_points"]),
            models.Index(fields=["placement"]),
        ]

    def __str__(self):
        return f"{self.team.name} - {self.get_placement_display()} ({self.computed_total_points} pts)"

    def compute_score(self):
        """Compute placement points + kills - penalties + bonuses using the scoring config."""
        from apps.matches.services.scoring import DEFAULT_SCORING_CONFIG, calculate_match_result

        result = calculate_match_result(
            placement=self.placement,
            kills=self.kills,
            penalty_points=self.penalty_points,
            bonus_points=self.bonus_points,
            config=DEFAULT_SCORING_CONFIG,
        )
        self.computed_placement_points = result["placement_points"]
        self.computed_total_points = result["total_points"]
        self.save(update_fields=["computed_placement_points", "computed_total_points"])
        return result


class TournamentGroupStanding(models.Model):
    """Aggregated standings for a team within a tournament group."""

    class Status(models.TextChoices):
        ACTIVE = "active", _("Active")
        ELIMINATED = "eliminated", _("Eliminated")

    tournament = models.ForeignKey(
        "tournaments.Tournament",
        on_delete=models.CASCADE,
        related_name="group_standings",
        verbose_name=_("tournament"),
    )
    group = models.ForeignKey(
        "tournaments.TournamentGroup",
        on_delete=models.CASCADE,
        related_name="standings",
        verbose_name=_("group"),
    )
    team = models.ForeignKey(
        "teams.Team",
        on_delete=models.CASCADE,
        related_name="tournament_group_standings",
        verbose_name=_("team"),
    )
    position = models.PositiveSmallIntegerField(_("position"))
    total_points = models.PositiveIntegerField(_("total points"), default=0)
    total_placement_points = models.PositiveIntegerField(
        _("total placement points"), default=0
    )
    total_kills = models.PositiveIntegerField(_("total kills"), default=0)
    total_wins = models.PositiveIntegerField(_("total wins"), default=0)
    total_matches = models.PositiveIntegerField(_("total matches"), default=0)
    status = models.CharField(
        _("status"),
        max_length=20,
        choices=Status.choices,
        default=Status.ACTIVE,
    )
    last_match_at = models.DateTimeField(_("last match at"), null=True, blank=True)
    created_at = models.DateTimeField(_("created at"), auto_now_add=True)
    updated_at = models.DateTimeField(_("updated at"), auto_now=True)

    class Meta:
        verbose_name = _("tournament group standing")
        verbose_name_plural = _("tournament group standings")
        ordering = ["position"]
        unique_together = [["tournament", "group", "team"]]

        indexes = [
            models.Index(fields=["tournament", "group", "position"]),
            models.Index(fields=["tournament", "-total_points"]),
        ]

    def __str__(self):
        return f"{self.team.name} - {self.group} ({self.position})"


class TournamentStanding(models.Model):
    """Overall tournament standings (across all groups)."""

    class Status(models.TextChoices):
        ACTIVE = "active", _("Active")
        ELIMINATED = "eliminated", _("Eliminated")

    tournament = models.ForeignKey(
        "tournaments.Tournament",
        on_delete=models.CASCADE,
        related_name="overall_standings",
        verbose_name=_("tournament"),
    )
    team = models.ForeignKey(
        "teams.Team",
        on_delete=models.CASCADE,
        related_name="tournament_overall_standings",
        verbose_name=_("team"),
    )
    position = models.PositiveSmallIntegerField(_("position"))
    total_points = models.PositiveIntegerField(_("total points"), default=0)
    total_placement_points = models.PositiveIntegerField(
        _("total placement points"), default=0
    )
    total_kills = models.PositiveIntegerField(_("total kills"), default=0)
    total_wins = models.PositiveIntegerField(_("total wins"), default=0)
    total_matches = models.PositiveIntegerField(_("total matches"), default=0)
    group = models.ForeignKey(
        "tournaments.TournamentGroup",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name=_("group"),
    )
    status = models.CharField(
        _("status"),
        max_length=20,
        choices=Status.choices,
        default=Status.ACTIVE,
    )
    created_at = models.DateTimeField(_("created at"), auto_now_add=True)
    updated_at = models.DateTimeField(_("updated at"), auto_now=True)

    class Meta:
        verbose_name = _("tournament overall standing")
        verbose_name_plural = _("tournament overall standings")
        ordering = ["position"]
        unique_together = [["tournament", "team"]]

        indexes = [
            models.Index(fields=["tournament", "position"]),
            models.Index(fields=["tournament", "-total_points"]),
        ]

    def __str__(self):
        return f"{self.team.name} - Position {self.position} ({self.total_points} pts)"