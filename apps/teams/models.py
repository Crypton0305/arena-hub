"""Team, roster, invitation, and history models for ArenaHub.

Rosters are stored as ``TeamMember`` rows (one per player) with unique
constraints — never as serialized strings.
"""

import re

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models
from django.utils import timezone
from django.utils.text import slugify
from django.utils.translation import gettext_lazy as _

from apps.teams.rules import MAX_ROSTER_LIMIT, get_game_rules, game_choices, team_type_label

INVITATION_VALID_DAYS = 7
TagValidator = RegexValidator(r"^[A-Z0-9]{2,5}$", "Tags are 2–5 letters or digits.")


def unique_team_slug(name: str, exclude_pk=None) -> str:
    """Return a unique slug derived from a team name."""
    base = slugify(f"{name}-{timezone.now().strftime('%H%M%S%f')}")[:120] or "team"
    candidate = base
    counter = 2
    qs = Team.objects.filter(slug=candidate)
    if exclude_pk:
        qs = qs.exclude(pk=exclude_pk)
    while qs.exists():
        candidate = f"{base}-{counter}"
        counter += 1
        qs = Team.objects.filter(slug=candidate)
        if exclude_pk:
            qs = qs.exclude(pk=exclude_pk)
    return candidate


class Team(models.Model):
    """A competitive roster bound to one game and led by a captain."""

    name = models.CharField(_("team name"), max_length=80, unique=True)
    tag = models.CharField(
        _("team tag"), max_length=5, validators=[TagValidator], db_index=True
    )
    slug = models.SlugField(_("slug"), max_length=140, unique=True)
    logo = models.ImageField(_("logo"), upload_to="team_logos/", blank=True, null=True)
    game = models.CharField(_("game"), max_length=64, choices=game_choices())
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="teams",
        verbose_name=_("organization"),
    )
    captain = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="captained_teams",
        verbose_name=_("captain"),
    )
    # Maximum roster size; may exceed the game's starting size to allow substitutes.
    max_players = models.PositiveSmallIntegerField(_("max players"), default=5)
    region = models.CharField(_("region"), max_length=64, blank=True)
    description = models.TextField(_("description"), max_length=1000, blank=True)
    is_recruiting = models.BooleanField(_("recruiting"), default=True)
    is_active = models.BooleanField(_("active"), default=True)
    created_at = models.DateTimeField(_("created at"), auto_now_add=True)
    updated_at = models.DateTimeField(_("updated at"), auto_now=True)

    class Meta:
        verbose_name = _("team")
        verbose_name_plural = _("teams")
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.name} [{self.tag}]"

    def clean(self):
        if self.max_players is None or not (
            1 <= self.max_players <= MAX_ROSTER_LIMIT
        ):
            raise ValidationError(
                {"max_players": f"Roster size must be between 1 and {MAX_ROSTER_LIMIT}."}
            )
        required = get_game_rules(self.game)["roster_size"]
        if self.max_players < required:
            raise ValidationError(
                {
                    "max_players": (
                        f"{self.get_game_display()} requires at least {required} "
                        "player(s) on the roster."
                    )
                }
            )

    @property
    def active_members_count(self) -> int:
        return self.members.count()

    @property
    def team_type(self) -> str:
        return team_type_label(self.max_players)

    @property
    def has_open_slots(self) -> bool:
        return self.active_members_count < self.max_players

    def is_captain(self, user) -> bool:
        return user.is_authenticated and user.pk == self.captain_id


class TeamMember(models.Model):
    """One player's place on a team roster."""

    class Role(models.TextChoices):
        CAPTAIN = "captain", _("Captain")
        MEMBER = "member", _("Member")

    team = models.ForeignKey(
        Team, on_delete=models.CASCADE, related_name="members", verbose_name=_("team")
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="team_memberships",
        verbose_name=_("player"),
    )
    role = models.CharField(
        _("role"), max_length=20, choices=Role.choices, default=Role.MEMBER
    )
    joined_at = models.DateTimeField(_("joined at"), auto_now_add=True)

    class Meta:
        verbose_name = _("team member")
        verbose_name_plural = _("team members")
        ordering = ["-joined_at"]
        constraints = [
            models.UniqueConstraint(fields=["team", "user"], name="uniq_team_member"),
        ]

    def __str__(self) -> str:
        return f"{self.user} — {self.team} ({self.role})"


class TeamInvitation(models.Model):
    """Invitation from a team captain asking a player to join the roster."""

    class Status(models.TextChoices):
        PENDING = "pending", _("Pending")
        ACCEPTED = "accepted", _("Accepted")
        DECLINED = "declined", _("Declined")
        CANCELLED = "cancelled", _("Cancelled")

    team = models.ForeignKey(
        Team, on_delete=models.CASCADE, related_name="invitations", verbose_name=_("team")
    )
    invitee = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="team_invitations",
        verbose_name=_("invitee"),
    )
    inviter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="team_invitations_sent",
        verbose_name=_("inviter"),
    )
    message = models.CharField(_("message"), max_length=300, blank=True)
    status = models.CharField(
        _("status"),
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )
    created_at = models.DateTimeField(_("created at"), auto_now_add=True)
    expires_at = models.DateTimeField(_("expires at"))
    responded_at = models.DateTimeField(_("responded at"), null=True, blank=True)

    class Meta:
        verbose_name = _("team invitation")
        verbose_name_plural = _("team invitations")
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["team", "invitee"],
                condition=models.Q(status="pending"),
                name="uniq_pending_team_invitation",
            )
        ]

    def save(self, *args, **kwargs):
        if self.expires_at is None:
            self.expires_at = timezone.now() + timezone.timedelta(days=INVITATION_VALID_DAYS)
        super().save(*args, **kwargs)

    @property
    def is_pending(self) -> bool:
        return self.status == self.Status.PENDING and self.expires_at > timezone.now()


class TeamHistory(models.Model):
    """Append-only log of a team's notable events."""

    class EventType(models.TextChoices):
        CREATED = "created", _("Created")
        UPDATED = "updated", _("Updated")
        MEMBER_JOINED = "member_joined", _("Member joined")
        MEMBER_LEFT = "member_left", _("Member left")
        MEMBER_REMOVED = "member_removed", _("Member removed")
        CAPTAIN_TRANSFERRED = "captain_transferred", _("Captaincy transferred")

    team = models.ForeignKey(
        Team, on_delete=models.CASCADE, related_name="history", verbose_name=_("team")
    )
    event_type = models.CharField(_("event type"), max_length=30, choices=EventType.choices)
    description = models.CharField(_("description"), max_length=255)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="team_history_entries",
        verbose_name=_("actor"),
    )
    created_at = models.DateTimeField(_("created at"), auto_now_add=True)

    class Meta:
        verbose_name = _("team history entry")
        verbose_name_plural = _("team history entries")
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.team}: {self.description}"


def _clean_tag(value: str) -> str:
    """Uppercase tag and validate its shape."""
    value = (value or "").strip().upper()
    TagValidator(value)
    if not re.match(r"^[A-Z0-9]{2,5}$", value):
        raise ValidationError("Tags are 2–5 letters or digits.")
    return value
