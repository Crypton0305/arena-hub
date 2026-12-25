"""Public-facing forms for ArenaHub core pages."""

import logging

from django import forms

logger = logging.getLogger("apps.core")

CONTACT_CATEGORIES = [
    ("general", "General Inquiry"),
    ("tournament_support", "Tournament Support"),
    ("organizer_onboarding", "Organizer Onboarding"),
    ("bug_report", "Bug Report"),
    ("partnership", "Partnership & Media"),
]


class ContactForm(forms.Form):
    """Validated contact inquiry form (submissions are logged until the notification backend ships)."""

    name = forms.CharField(
        label="Full Name",
        max_length=100,
        min_length=2,
    )
    email = forms.EmailField(label="Email Address")
    category = forms.ChoiceField(
        label="Inquiry Category",
        choices=CONTACT_CATEGORIES,
        initial="general",
    )
    subject = forms.CharField(label="Subject", max_length=150)
    message = forms.CharField(
        label="Message",
        min_length=20,
        max_length=2000,
        widget=forms.Textarea,
        help_text="Include tournament names, event links, or team details where relevant.",
    )

    def clean_message(self) -> str:
        return self.cleaned_data["message"].strip()
