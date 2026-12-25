"""Authentication forms for ArenaHub public accounts (frontend-ready, real auth backend)."""

from django import forms
from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.password_validation import validate_password
from django.db.models import Q

from apps.accounts.models import OrganizerApplication, PlayerGameID
from apps.organizations.models import Organization, OrganizationMembership

User = get_user_model()


class LoginForm(forms.Form):
    """Sign-in form accepting username or email address with a remember-me option."""

    username = forms.CharField(
        label="Username or Email",
        max_length=150,
    )
    password = forms.CharField(
        label="Password",
        strip=False,
        widget=forms.PasswordInput,
    )
    remember_me = forms.BooleanField(
        label="Keep me signed in",
        required=False,
        initial=True,
    )

    def __init__(self, *args, request=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.request = request
        self.user = None

    def clean(self):
        cleaned_data = super().clean()
        username = cleaned_data.get("username")
        password = cleaned_data.get("password")

        if username and password:
            user = authenticate(self.request, username=username, password=password)
            if user is None:
                # Fall back to email-based authentication
                try:
                    email_user = User.objects.get(email__iexact=username)
                    user = authenticate(
                        self.request, username=email_user.username, password=password
                    )
                except (User.DoesNotExist, User.MultipleObjectsReturned):
                    user = None

            if user is None:
                # Distinguish deactivated accounts from invalid credentials
                lookup = (
                    User.objects.filter(Q(username__iexact=username) | Q(email__iexact=username))
                    .order_by("id")
                    .first()
                )
                if lookup is not None and lookup.is_suspended:
                    raise forms.ValidationError(
                        "This account has been suspended. Contact support for assistance.",
                        code="suspended",
                    )
                if lookup is not None and not lookup.is_active:
                    raise forms.ValidationError(
                        "This account has been deactivated. Contact support for assistance.",
                        code="inactive",
                    )
                raise forms.ValidationError(
                    "No active account found with those credentials.", code="invalid_login"
                )
            self.user = user

        return cleaned_data

    def get_user(self):
        return self.user


class RegisterForm(forms.ModelForm):
    """Registration form creating Player or Organizer accounts on the custom User model."""

    role = forms.ChoiceField(
        label="I am joining as",
        choices=[
            (User.Role.PLAYER, User.Role.PLAYER.label),
            (User.Role.ORGANIZER, User.Role.ORGANIZER.label),
        ],
        initial=User.Role.PLAYER,
        help_text="Players compete in events; organizers host and manage tournaments.",
    )
    password1 = forms.CharField(
        label="Password",
        strip=False,
        widget=forms.PasswordInput,
        help_text="Use at least 8 characters with a mix of letters and numbers.",
    )
    password2 = forms.CharField(
        label="Confirm Password",
        strip=False,
        widget=forms.PasswordInput,
    )
    accept_terms = forms.BooleanField(
        label="I agree to the Terms & Conditions and Privacy Policy",
        required=False,
    )

    class Meta:
        model = User
        fields = ["username", "email", "role"]

    def clean_password2(self):
        password1 = self.cleaned_data.get("password1")
        password2 = self.cleaned_data.get("password2")
        if password1 and password2 and password1 != password2:
            raise forms.ValidationError("The two password fields did not match.", code="password_mismatch")
        validate_password(password2, user=self.instance)
        return password2

    def clean_accept_terms(self):
        if not self.cleaned_data.get("accept_terms"):
            raise forms.ValidationError(
                "You must accept the Terms & Conditions to create an account.",
                code="terms_required",
            )
        return self.cleaned_data["accept_terms"]

    def save(self, commit: bool = True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password1"])
        if commit:
            user.save()
        return user


class ProfileForm(forms.ModelForm):
    """Profile editing: names, avatar, contact details, bio, and email.

    Changing the email address resets verification (the view re-sends the
    verification email for the new address).
    """

    class Meta:
        model = User
        fields = [
            "first_name",
            "last_name",
            "display_name",
            "email",
            "avatar",
            "country",
            "phone_number",
            "discord_handle",
            "bio",
        ]

    def clean_email(self):
        return self.cleaned_data["email"].strip().lower()

    def clean_bio(self):
        return self.cleaned_data["bio"].strip()


class GameIDForm(forms.ModelForm):
    """Add a game-specific player identifier to a user's profile."""

    class Meta:
        model = PlayerGameID
        fields = ["game", "in_game_id"]

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        from apps.core.preview_data import GAMES

        game_choices = [(game["slug"], game["name"]) for game in GAMES]
        self.fields["game"] = forms.ChoiceField(
            label="Game",
            choices=game_choices,
        )
        self.fields["in_game_id"].label = "In-Game ID / Player Handle"
        self.fields["in_game_id"].help_text = (
            "For example a Riot ID, Steam handle, or EA account name."
        )

    def clean_game(self):
        game = self.cleaned_data["game"]
        if self.user and PlayerGameID.objects.filter(user=self.user, game=game).exists():
            raise forms.ValidationError(
                "You already have an ID saved for that game.", code="duplicate_game"
            )
        return game


class OrganizerApplicationForm(forms.ModelForm):
    """Application form for users requesting verified organizer status."""

    class Meta:
        model = OrganizerApplication
        fields = [
            "organization_name",
            "region",
            "website",
            "discord_handle",
            "description",
        ]
        labels = {
            "organization_name": "Organization Name",
            "region": "Primary Region",
            "website": "Website (optional)",
            "discord_handle": "Discord Handle (optional)",
            "description": "About Your Organization",
        }
        help_texts = {
            "description": (
                "Describe your organization, the events you plan to run, and your "
                "team's experience (minimum 50 characters)."
            )
        }

    def clean_organization_name(self):
        return self.cleaned_data["organization_name"].strip()

    def clean_description(self):
        description = self.cleaned_data["description"].strip()
        if len(description) < 50:
            raise forms.ValidationError(
                "Please provide at least 50 characters describing your organization.",
                code="description_too_short",
            )
        return description


class OrganizationForm(forms.ModelForm):
    """Organization profile editing for owner/manager members."""

    class Meta:
        model = Organization
        fields = [
            "name",
            "tagline",
            "description",
            "logo",
            "region",
            "website",
            "discord_handle",
        ]

    def clean_name(self):
        name = self.cleaned_data["name"].strip()
        if Organization.objects.exclude(pk=self.instance.pk).filter(name=name).exists():
            raise forms.ValidationError(
                "An organization with this name already exists.", code="duplicate_name"
            )
        return name


class MemberAddForm(forms.Form):
    """Add an existing user to an organization with a role."""

    username = forms.CharField(
        label="Username",
        max_length=150,
        help_text="The ArenaHub username of the person to add.",
    )
    role = forms.ChoiceField(label="Assign Role")

    def __init__(self, *args, available_roles=None, **kwargs):
        super().__init__(*args, **kwargs)
        roles = available_roles or [
            (OrganizationMembership.OrgRole.MEMBER, OrganizationMembership.OrgRole.MEMBER.label)
        ]
        self.fields["role"].choices = roles

    def clean_username(self):
        username = self.cleaned_data["username"].strip()
        try:
            member_user = User.objects.get(username__iexact=username)
        except User.DoesNotExist:
            raise forms.ValidationError(
                "No ArenaHub account exists with that username.", code="unknown_user"
            )
        if not member_user.is_fully_active:
            raise forms.ValidationError(
                "That account is deactivated or suspended and cannot be added.",
                code="user_unavailable",
            )
        self.member_user = member_user
        return username


class SuspensionForm(forms.Form):
    """Reason collection for suspending a user account."""

    reason = forms.CharField(
        label="Suspension Reason",
        max_length=500,
        widget=forms.Textarea(attrs={"rows": 3}),
        help_text="Shared with platform admins; visible in the audit trail.",
    )
