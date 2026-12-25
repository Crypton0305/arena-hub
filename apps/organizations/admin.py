from django.contrib import admin

from .models import Organization, OrganizationInvitation, OrganizationMembership


class OrganizationMembershipInline(admin.TabularInline):
    model = OrganizationMembership
    extra = 0


@admin.register(Organization)
class OrganizationAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "slug",
        "region",
        "is_verified",
        "is_active",
        "created_by",
        "approved_by",
        "created_at",
    )
    list_filter = ("is_verified", "is_active")
    search_fields = ("name", "slug", "region")
    readonly_fields = ("created_at", "updated_at")
    inlines = [OrganizationMembershipInline]


@admin.register(OrganizationMembership)
class OrganizationMembershipAdmin(admin.ModelAdmin):
    list_display = ("user", "organization", "role", "is_active", "joined_at")
    list_filter = ("role", "is_active")
    search_fields = ("user__username", "organization__name")


@admin.register(OrganizationInvitation)
class OrganizationInvitationAdmin(admin.ModelAdmin):
    list_display = ("organization", "invitee", "role", "status", "created_at", "expires_at")
    list_filter = ("status", "role")
    search_fields = ("organization__name", "invitee__username")
