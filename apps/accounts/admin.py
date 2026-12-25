from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from .models import OrganizerApplication, PlayerGameID, User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """Django Admin configuration for the custom ArenaHub User model."""

    list_display = (
        "username",
        "email",
        "display_name",
        "role",
        "email_verified",
        "is_suspended",
        "is_staff",
        "is_active",
        "created_at",
    )
    list_filter = (
        "role",
        "email_verified",
        "is_suspended",
        "is_staff",
        "is_superuser",
        "is_active",
    )
    search_fields = ("username", "email", "display_name", "first_name", "last_name")
    ordering = ("username",)
    readonly_fields = (
        "created_at",
        "updated_at",
        "last_login",
        "date_joined",
        "suspended_at",
    )
    actions = ["suspend_users", "reactivate_users", "verify_emails"]

    fieldsets = (
        (None, {"fields": ("username", "password")}),
        (
            _("Personal info"),
            {
                "fields": (
                    "first_name",
                    "last_name",
                    "email",
                    "email_verified",
                    "display_name",
                    "avatar",
                    "bio",
                    "country",
                    "phone_number",
                    "discord_handle",
                )
            },
        ),
        (
            _("ArenaHub role"),
            {"fields": ("role",)},
        ),
        (
            _("Permissions"),
            {
                "fields": (
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "groups",
                    "user_permissions",
                ),
            },
        ),
        (
            _("Suspension"),
            {"fields": ("is_suspended", "suspension_reason", "suspended_at")},
        ),
        (
            _("Important dates"),
            {"fields": ("last_login", "date_joined", "created_at", "updated_at")},
        ),
    )

    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": ("username", "email", "role", "password1", "password2"),
            },
        ),
    )

    @admin.action(description="Suspend selected users")
    def suspend_users(self, request, queryset):
        count = 0
        for user in queryset:
            if user == request.user or (user.is_superuser and not request.user.is_superuser):
                continue
            user.is_suspended = True
            user.suspension_reason = "Suspended via Django admin."
            user.suspended_at = timezone.now()
            user.save(
                update_fields=["is_suspended", "suspension_reason", "suspended_at", "updated_at"]
            )
            count += 1
        self.message_user(request, f"{count} user(s) suspended.")

    @admin.action(description="Reactivate selected users")
    def reactivate_users(self, request, queryset):
        count = queryset.update(
            is_suspended=False, suspension_reason="", suspended_at=None
        )
        self.message_user(request, f"{count} user(s) reactivated.")

    @admin.action(description="Mark selected users' emails as verified")
    def verify_emails(self, request, queryset):
        count = queryset.update(email_verified=True)
        self.message_user(request, f"{count} user(s) marked as verified.")


@admin.register(PlayerGameID)
class PlayerGameIDAdmin(admin.ModelAdmin):
    list_display = ("user", "game", "in_game_id", "created_at")
    list_filter = ("game",)
    search_fields = ("user__username", "user__email", "in_game_id")


@admin.register(OrganizerApplication)
class OrganizerApplicationAdmin(admin.ModelAdmin):
    list_display = (
        "organization_name",
        "user",
        "status",
        "reviewed_by",
        "reviewed_at",
        "created_at",
    )
    list_filter = ("status",)
    search_fields = ("organization_name", "user__username", "user__email")
    readonly_fields = ("created_at", "updated_at", "reviewed_at")
