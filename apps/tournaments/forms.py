"""Tournament forms: creation, editing, and group management."""

from django import forms
from django.core.exceptions import ValidationError
from django.core.validators import validate_slug

from .models import Tournament, TournamentGroup


class TournamentCreateForm(forms.Form):
    """Form for creating a new tournament."""

    title = forms.CharField(max_length=200, label="Tournament Title")
    slug = forms.SlugField(max_length=200, validators=[validate_slug], label="Slug")
    game_slug = forms.ChoiceField(
        label="Game",
        choices=[],
        # Choices populated dynamically in the view
    )
    organization = forms.ChoiceField(
        label="Organization",
        choices=[],  # populated dynamically in the view
    )
    description = forms.CharField(
        widget=forms.Textarea(attrs={"rows": 3}), required=False, label="Description"
    )
    format = forms.ChoiceField(
        label="Format",
        choices= Tournament.Format.choices,
        initial=Tournament.Format.SINGLE_ELIMINATION,
    )
    team_size = forms.IntegerField(
        min_value=1,
        initial=5,
        label="Team Size",
        help_text="Number of players per team (1 for solo, 5 for 5v5, etc.)",
    )
    max_teams = forms.IntegerField(
        min_value=1,
        initial=16,
        label="Maximum Teams",
    )
    prize_pool = forms.CharField(
        max_length=100, required=False, label="Prize Pool"
    )
    entry_fee = forms.CharField(
        max_length=50, required=False, label="Entry Fee"
    )
    rules_text = forms.CharField(
        widget=forms.Textarea(attrs={"rows": 3}),
        required=False,
        label="Tournament Rules",
    )
    registration_deadline = forms.DateTimeField(
        widget=forms.DateTimeInput(attrs={"type": "datetime-local"}),
        label="Registration Deadline",
    )
    start_date = forms.DateTimeField(
        widget=forms.DateTimeInput(attrs={"type": "datetime-local"}),
        label="Start Date",
    )
    end_date = forms.DateTimeField(
        widget=forms.DateTimeInput(attrs={"type": "datetime-local"}),
        label="End Date",
    )


class TournamentEditForm(forms.ModelForm):
    """Form for editing an existing tournament."""

    class Meta:
        model = Tournament
        fields = [
            "title", "description", "format", "team_size", "max_teams",
            "prize_pool", "entry_fee", "rules_text",
            "registration_deadline", "start_date", "end_date", "status",
        ]
        widgets = {
            "registration_deadline": forms.DateTimeInput(attrs={"type": "datetime-local"}),
            "start_date": forms.DateTimeInput(attrs={"type": "datetime-local"}),
            "end_date": forms.DateTimeInput(attrs={"type": "datetime-local"}),
        }


class TournamentGroupForm(forms.ModelForm):
    """Form for creating/editing a tournament group."""

    class Meta:
        model = TournamentGroup
        fields = ["name", "max_teams", "assignment_method", "order"]
        widgets = {
            "order": forms.HiddenInput(),
        }