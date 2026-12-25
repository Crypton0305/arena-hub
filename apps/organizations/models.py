"""Organization and membership models for ArenaHub.

Real organizer records backing dashboards, memberships, and permissions.
Public directory pages continue using preview data until the public-facing
integration phase.
"""

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

INVITATION_VALID_DAYS = 7


class Organization(models.Model):
    """An esports organization approved by platform administrators."""

    name = models.CharField(_("name"), max_length=120, unique=True)
    slug = models.SlugField(_("slug"), max_length=140, unique=True)
    tagline = models.CharField(_("tagline"), max_length=160, blank=True)
    description = models.TextField(_("description"), max_length=2000, blank=True)
    logo = models.ImageField(
        _("logo"),
        upload_to="org_logos/",
        blank=True,
        null=True,
    )
    banner = models.ImageField(
        _("banner"),
        upload_to="org_banners/",
        blank=True,
        null=True,
    )
    email = models.EmailField(_("contact email"), blank=True)
    region = models.CharField(_("region"), max_length=80, blank=True)
    website = models.URLField(_("website"), blank=True)
    discord_handle = models.CharField(_("discord handle"), max_length=64, blank=True)

    is_verified = models.BooleanField(_("verified"), default=False)
    is_active = models.BooleanField(_("active"), default=True)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_organizations",
        verbose_name=_("created by"),
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_organizations",
        verbose_name=_("approved by"),
    )

    created_at = models.DateTimeField(_("created at"), auto_now_add=True)
    updated_at = models.DateTimeField(_("updated at"), auto_now=True)

    class Meta:
        verbose_name = _("organization")
        verbose_name_plural = _("organizations")
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name

    @property
    def active_members_count(self) -> int:
        return self.memberships.filter(is_active=True).count()


class OrganizationMembership(models.Model):
    """A user's membership within an organization with an assigned role."""

    class OrgRole(models.TextChoices):
        OWNER = "owner", _("Owner")
        MANAGER = "manager", _("Manager")
        MEMBER = "member", _("Member")

    # Roles allowed to manage organization resources and members
    MANAGER_ROLES = (OrgRole.OWNER, OrgRole.MANAGER)

    organization = models.ForeignKey(
        Organization,
        on_delete=models.CASCADE,
        related_name="memberships",
        verbose_name=_("organization"),
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="org_memberships",
        verbose_name=_("member"),
    )
    role = models.CharField(
        _("role"),
        max_length=20,
        choices=OrgRole.choices,
        default=OrgRole.MEMBER,
        db_index=True,
    )
    is_active = models.BooleanField(_("active"), default=True)
    joined_at = models.DateTimeField(_("joined at"), auto_now_add=True)
    updated_at = models.DateTimeField(_("updated at"), auto_now=True)

    class Meta:
        verbose_name = _("organization membership")
        verbose_name_plural = _("organization memberships")
        ordering = ["organization", "joined_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "user"],
                name="uniq_membership_per_org_user",
            )
        ]

    def __str__(self) -> str:
        return f"{self.user} — {self.organization} ({self.role})"

    @property
    def can_manage(self) -> bool:
        return self.is_active and self.role in self.MANAGER_ROLES


class OrganizationInvitation(models.Model):
    """Invitation for a registered user to join an organization's staff."""

    class Status(models.TextChoices):
        PENDING = "pending", _("Pending")
        ACCEPTED = "accepted", _("Accepted")
        DECLINED = "declined", _("Declined")
        CANCELLED = "cancelled", _("Cancelled")

    organization = models.ForeignKey(
        Organization,
        on_delete=models.CASCADE,
        related_name="invitations",
        verbose_name=_("organization"),
    )
    invitee = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="org_invitations",
        verbose_name=_("invitee"),
    )
    inviter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="org_invitations_sent",
        verbose_name=_("inviter"),
    )
    role = models.CharField(
        _("staff role"),
        max_length=20,
        choices=OrganizationMembership.OrgRole.choices,
        default=OrganizationMembership.OrgRole.MEMBER,
    )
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
        verbose_name = _("organization invitation")
        verbose_name_plural = _("organization invitations")
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "invitee"],
                condition=models.Q(status="pending"),
                name="uniq_pending_org_invitation",
            )
        ]

    def save(self, *args, **kwargs):
        if self.expires_at is None:
            self.expires_at = timezone.now() + timezone.timedelta(days=INVITATION_VALID_DAYS)
        super().save(*args, **kwargs)

    def clean(self):
        if self.role not in (
            OrganizationMembership.OrgRole.MANAGER,
            OrganizationMembership.OrgRole.MEMBER,
        ):
            raise ValidationError({"role": "Invitations can only grant manager or member roles."})
        if self.organization_id and self.invitee_id:
            if self.organization.memberships.filter(
                user_id=self.invitee_id, is_active=True
            ).exists():
                raise ValidationError("This user is already a member of the organization.")

    @property
    def is_pending(self) -> bool:
        return self.status == self.Status.PENDING and self.expires_at > timezone.now()
