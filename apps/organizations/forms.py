"""Forms for creating and editing organizations and inviting staff."""

from django import forms
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError

from apps.organizations.models import Organization, OrganizationInvitation, OrganizationMembership

User = get_user_model()


class OrganizationForm(forms.ModelForm):
    """Organization profile: identity, logo, banner, description, contact."""

    class Meta:
        model = Organization
        fields = [
            "name",
            "tagline",
            "description",
            "logo",
            "banner",
            "region",
            "website",
            "discord_handle",
            "email",
        ]
        labels = {
            "discord_handle": "Discord Handle",
            "email": "Contact Email",
        }
        help_texts = {
            "description": "Up to 2000 characters describing your organization.",
        }

    def clean_name(self):
        name = self.cleaned_data["name"].strip()
        if Organization.objects.exclude(pk=self.instance.pk).filter(name=name).exists():
            raise ValidationError("An organization with this name already exists.")
        return name


class StaffInviteForm(forms.Form):
    """Invite a registered user to the organization's staff."""

    username = forms.CharField(label="Username", max_length=150)

    def __init__(self, *args, available_roles=None, organization=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.organization = organization
        roles = available_roles or [
            (OrganizationMembership.OrgRole.MEMBER, OrganizationMembership.OrgRole.MEMBER.label)
        ]
        self.fields["role"] = forms.ChoiceField(label="Staff Role", choices=roles)

    def clean_username(self):
        username = self.cleaned_data["username"].strip()
        try:
            self.invitee = User.objects.get(username__iexact=username)
        except User.DoesNotExist:
            raise ValidationError("No ArenaHub account exists with that username.")
        if not self.invitee.is_active or self.invitee.is_suspended:
            raise ValidationError("That account is not active.")
        return username

    def clean(self):
        cleaned = super().clean()
        invitee = getattr(self, "invitee", None)
        if invitee is None or self.organization is None:
            return cleaned
        if self.organization.memberships.filter(user=invitee, is_active=True).exists():
            raise ValidationError(f"{invitee} is already a member of this organization.")
        if OrganizationInvitation.objects.filter(
            organization=self.organization,
            invitee=invitee,
            status=OrganizationInvitation.Status.PENDING,
        ).exists():
            raise ValidationError(f"{invitee} already has a pending invitation.")
        return cleaned
