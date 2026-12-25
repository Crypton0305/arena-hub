from django.contrib import admin

from .models import Team, TeamHistory, TeamInvitation, TeamMember


class TeamMemberInline(admin.TabularInline):
    model = TeamMember
    extra = 0


@admin.register(Team)
class TeamAdmin(admin.ModelAdmin):
    list_display = ("name", "tag", "game", "captain", "organization", "max_players", "is_active")
    list_filter = ("game", "is_active", "is_recruiting")
    search_fields = ("name", "tag", "captain__username")
    inlines = [TeamMemberInline]


@admin.register(TeamMember)
class TeamMemberAdmin(admin.ModelAdmin):
    list_display = ("user", "team", "role", "joined_at")
    list_filter = ("role", "team__game")
    search_fields = ("user__username", "team__name")


@admin.register(TeamInvitation)
class TeamInvitationAdmin(admin.ModelAdmin):
    list_display = ("team", "invitee", "status", "created_at", "expires_at")
    list_filter = ("status",)
    search_fields = ("team__name", "invitee__username")


@admin.register(TeamHistory)
class TeamHistoryAdmin(admin.ModelAdmin):
    list_display = ("team", "event_type", "description", "actor", "created_at")
    list_filter = ("event_type",)
    search_fields = ("team__name", "description")
