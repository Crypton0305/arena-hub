"""Forms for team creation, editing, and invitations."""

from django import forms
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError

from apps.organizations.models import Organization
from apps.teams.models import Team
from apps.teams.rules import MAX_ROSTER_LIMIT, game_choices, get_game_rules

User = get_user_model()


class TeamForm(forms.ModelForm):
    """Create or edit a team. Roster size is validated against the game."""

    game = forms.ChoiceField(label="Game", choices=game_choices())
    max_players = forms.IntegerField(
        label="Roster size",
        min_value=1,
        max_value=MAX_ROSTER_LIMIT,
        help_text="Maximum players on the roster. Squad games allow extra substitutes.",
    )

    class Meta:
        model = Team
        fields = [
            "name",
            "tag",
            "game",
            "logo",
            "organization",
            "max_players",
            "region",
            "description",
            "is_recruiting",
        ]
        labels = {
            "tag": "Team Tag",
            "is_recruiting": "We are recruiting players",
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        managed = Organization.objects.filter(
            is_active=True,
            memberships__user=user,
            memberships__is_active=True,
            memberships__role__in=("owner", "manager"),
        )
        if user is not None and not user.is_platform_admin:
            self.fields["organization"].queryset = managed
            if not managed.exists():
                self.fields["organization"].disabled = True
        else:
            self.fields["organization"].queryset = Organization.objects.filter(is_active=True)
        if self.instance.pk:
            self.fields["game"].disabled = True

    def clean_tag(self):
        value = (self.cleaned_data.get("tag") or "").strip().upper()
        qs = Team.objects.exclude(pk=self.instance.pk).filter(tag__iexact=value)
        if qs.exists():
            raise ValidationError("Another team already uses this tag.")
        return value

    def clean(self):
        cleaned = super().clean()
        if self.instance.pk and "game" in self.changed_data:
            raise ValidationError({"game": "A team's game cannot be changed after creation."})
        game = self.instance.game if self.fields["game"].disabled else cleaned.get("game")
        size = cleaned.get("max_players")
        if game and size is not None:
            required = get_game_rules(game)["roster_size"]
            if size < required:
                raise ValidationError(
                    {
                        "max_players": (
                            f"{dict(game_choices())[game]} requires at least "
                            f"{required} player(s)."
                        )
                    }
                )
        return cleaned

    def save(self, commit=True):
        team = super().save(commit=False)
        if not team.pk:
            team.captain = self.user
        if commit:
            team.save()
        return team


class TeamInviteForm(forms.Form):
    """Invite a registered player by username."""

    username = forms.CharField(label="Username", max_length=150)
    message = forms.CharField(
        label="Message (optional)", max_length=300, required=False,
        widget=forms.Textarea(attrs={"rows": 2}),
    )

    def clean_username(self):
        username = self.cleaned_data["username"].strip()
        try:
            self.invitee = User.objects.get(username__iexact=username)
        except User.DoesNotExist:
            raise ValidationError("No ArenaHub account exists with that username.")
        if not self.invitee.is_active or self.invitee.is_suspended:
            raise ValidationError("That account is not active.")
        return username
