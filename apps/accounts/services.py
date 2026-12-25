"""Account services: email verification and organization provisioning."""

import logging

from django.conf import settings
from django.core.mail import send_mail
from django.core.signing import BadSignature, SignatureExpired, dumps, loads
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify

from apps.accounts.models import OrganizerApplication, User
from apps.organizations.models import Organization, OrganizationMembership

logger = logging.getLogger("apps.accounts")


def send_verification_email(request, user) -> bool:
    """Send a signed, time-limited email verification link. Returns success."""
    token = dumps(
        {"uid": user.pk, "email": user.email},
        salt=settings.EMAIL_VERIFICATION_SALT,
    )
    verification_url = request.build_absolute_uri(
        reverse("accounts:verify_email", args=[token])
    )
    subject = "Verify your ArenaHub email address"
    message = (
        f"Hi {user},\n\n"
        "Welcome to ArenaHub! Please confirm your email address by visiting:\n\n"
        f"{verification_url}\n\n"
        "This link is valid for 3 days. If you did not create this account, "
        "you can safely ignore this email.\n\n"
        "— The ArenaHub Team"
    )
    try:
        send_mail(
            subject,
            message,
            settings.DEFAULT_FROM_EMAIL,
            [user.email],
            fail_silently=False,
        )
    except Exception:
        logger.exception("Failed to send verification email to user %s.", user.pk)
        return False
    logger.info("Verification email sent to user %s.", user.pk)
    return True


def verify_email_token(token):
    """Validate an email verification token.

    Returns ``(user, None)`` on success or ``(None, reason)`` on failure with
    ``reason`` in {"invalid", "expired", "unknown_user"}.
    """
    try:
        data = loads(
            token,
            salt=settings.EMAIL_VERIFICATION_SALT,
            max_age=settings.EMAIL_VERIFICATION_MAX_AGE,
        )
    except SignatureExpired:
        return None, "expired"
    except BadSignature:
        return None, "invalid"

    user = User.objects.filter(pk=data.get("uid"), email=data.get("email")).first()
    if user is None:
        return None, "unknown_user"
    return user, None


def _unique_organization_slug(base_name: str) -> str:
    """Generate a unique slug from an organization name."""
    base = slugify(base_name)[:120] or "organization"
    candidate = base
    counter = 2
    while Organization.objects.filter(slug=candidate).exists():
        candidate = f"{base}-{counter}"
        counter += 1
    return candidate


def create_organization_from_application(
    application: OrganizerApplication, approved_by: User
) -> Organization:
    """Provision an approved organizer's organization, membership, and role."""
    organization = Organization.objects.create(
        name=application.organization_name,
        slug=_unique_organization_slug(application.organization_name),
        region=application.region,
        website=application.website,
        discord_handle=application.discord_handle,
        description=application.description,
        is_verified=True,
        is_active=True,
        created_by=application.user,
        approved_by=approved_by,
    )
    OrganizationMembership.objects.create(
        organization=organization,
        user=application.user,
        role=OrganizationMembership.OrgRole.OWNER,
    )
    # Upgrade a player's primary role; never downgrade organizers/admins.
    if application.user.role == User.Role.PLAYER:
        application.user.role = User.Role.ORGANIZER
        application.user.save(update_fields=["role", "updated_at"])
    logger.info(
        "Organization %s created from application %s.", organization.slug, application.pk
    )
    return organization


def mark_application_reviewed(application: OrganizerApplication, reviewer: User) -> None:
    application.reviewed_by = reviewer
    application.reviewed_at = timezone.now()
    application.save(
        update_fields=["status", "review_notes", "reviewed_by", "reviewed_at", "updated_at"]
    )
