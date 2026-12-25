"""Custom user model for ArenaHub with roles, suspension, and verification.

Defined before the first migration so authentication, roles, and profile
fields can be extended cleanly across development phases.
"""

from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils.translation import gettext_lazy as _


class User(AbstractUser):
    """ArenaHub user supporting player, organizer, and platform admin roles.

    ``role`` is the user's primary self-declared type. Organizer authority
    additionally comes from approved ``OrganizationMembership`` records, so a
    user may participate as a player and also belong to an organization.
    """

    class Role(models.TextChoices):
        PLAYER = "player", _("Player")
        ORGANIZER = "organizer", _("Organizer")
        ADMIN = "admin", _("Admin")

    email = models.EmailField(_("email address"), unique=True)
    role = models.CharField(
        _("role"),
        max_length=20,
        choices=Role.choices,
        default=Role.PLAYER,
        db_index=True,
    )
    display_name = models.CharField(_("display name"), max_length=80, blank=True)
    avatar = models.ImageField(
        _("avatar"),
        upload_to="avatars/",
        blank=True,
        null=True,
    )
    bio = models.TextField(_("bio"), max_length=500, blank=True)
    country = models.CharField(_("country"), max_length=64, blank=True)
    phone_number = models.CharField(_("phone number"), max_length=32, blank=True)
    discord_handle = models.CharField(_("discord handle"), max_length=64, blank=True)

    # Email verification
    email_verified = models.BooleanField(_("email verified"), default=False)

    # Account suspension (independent from is_active activation)
    is_suspended = models.BooleanField(_("suspended"), default=False, db_index=True)
    suspension_reason = models.TextField(_("suspension reason"), blank=True)
    suspended_at = models.DateTimeField(_("suspended at"), null=True, blank=True)

    created_at = models.DateTimeField(_("created at"), auto_now_add=True)
    updated_at = models.DateTimeField(_("updated at"), auto_now=True)

    class Meta:
        verbose_name = _("user")
        verbose_name_plural = _("users")
        ordering = ["username"]

    def __str__(self) -> str:
        return self.display_name or self.username

    @property
    def is_player(self) -> bool:
        return self.role == self.Role.PLAYER

    @property
    def is_organizer(self) -> bool:
        return self.role == self.Role.ORGANIZER

    @property
    def is_platform_admin(self) -> bool:
        """Platform administrators manage the entire platform."""
        return self.role == self.Role.ADMIN or self.is_superuser

    @property
    def is_team_captain(self) -> bool:
        """Whether this user captains at least one team.

        Team models ship in the upcoming teams phase; until then this always
        returns False so templates and permissions can already reference it.
        """
        return False

    @property
    def has_organizer_access(self) -> bool:
        """Whether the user manages at least one organization (owner/manager)."""
        from apps.organizations.models import OrganizationMembership

        return self.org_memberships.filter(
            is_active=True,
            role__in=OrganizationMembership.MANAGER_ROLES,
        ).exists()

    @property
    def is_fully_active(self) -> bool:
        """Active and not suspended (suspension is enforced by backend/middleware)."""
        return self.is_active and not self.is_suspended


class PlayerGameID(models.Model):
    """A user's game-specific player identifier (e.g. Riot ID, EA handle)."""

    MAX_GAME_IDS_PER_USER = 8

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="game_ids",
        verbose_name=_("user"),
    )
    game = models.CharField(_("game"), max_length=64)
    in_game_id = models.CharField(_("in-game id"), max_length=100)
    created_at = models.DateTimeField(_("created at"), auto_now_add=True)

    class Meta:
        verbose_name = _("player game id")
        verbose_name_plural = _("player game ids")
        ordering = ["game", "created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "game"],
                name="uniq_player_game_id_per_user_game",
            )
        ]

    def __str__(self) -> str:
        return f"{self.user} — {self.game}: {self.in_game_id}"


class OrganizerApplication(models.Model):
    """Application to become a verified organizer on the platform."""

    class Status(models.TextChoices):
        PENDING = "pending", _("Pending")
        APPROVED = "approved", _("Approved")
        REJECTED = "rejected", _("Rejected")

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="organizer_applications",
        verbose_name=_("applicant"),
    )
    organization_name = models.CharField(_("organization name"), max_length=120)
    region = models.CharField(_("region"), max_length=80, blank=True)
    website = models.URLField(_("website"), blank=True)
    discord_handle = models.CharField(_("discord handle"), max_length=64, blank=True)
    description = models.TextField(_("description"), max_length=1000)

    status = models.CharField(
        _("status"),
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )
    reviewed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_applications",
        verbose_name=_("reviewed by"),
    )
    reviewed_at = models.DateTimeField(_("reviewed at"), null=True, blank=True)
    review_notes = models.TextField(_("review notes"), blank=True)

    created_at = models.DateTimeField(_("created at"), auto_now_add=True)
    updated_at = models.DateTimeField(_("updated at"), auto_now=True)

    class Meta:
        verbose_name = _("organizer application")
        verbose_name_plural = _("organizer applications")
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.organization_name} ({self.user} — {self.status})"
