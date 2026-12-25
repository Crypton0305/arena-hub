"""Admin configuration for ArenaHub matches."""

from django.contrib import admin

from apps.matches.models import Match, MatchResult, TournamentGroupStanding, TournamentStanding


@admin.register(Match)
class MatchAdmin(admin.ModelAdmin):
    list_display = ("__str__", "tournament", "group", "round_number", "match_number", "status")
    list_filter = ("tournament", "status", "round_number", "group")
    search_fields = ("tournament__title", "team_a__name", "team_b__name")
    readonly_fields = ("created_at",)

    def get_readonly_fields(self, request, obj=None):
        if obj and obj.status != Match.Status.SCHEDULED:
            return self.readonly_fields + ("team_a", "team_b", "round_type", "round_number", "match_number")
        return self.readonly_fields


@admin.register(MatchResult)
class MatchResultAdmin(admin.ModelAdmin):
    list_display = ("match", "team", "get_placement_display", "computed_total_points", "kills")
    list_filter = ("match__tournament", "placement", "match__group")
    search_fields = ("match__tournament__title", "team__name")
    readonly_fields = (
        "computed_placement_points",
        "computed_total_points",
        "recorded_at",
    )

    def get_placement_display(self, obj):
        return obj.get_placement_display()

    get_placement_display.short_description = "Placement"


@admin.register(TournamentGroupStanding)
class TournamentGroupStandingAdmin(admin.ModelAdmin):
    list_display = (
        "team",
        "tournament",
        "group",
        "position",
        "total_points",
        "total_wins",
        "total_matches",
        "status",
    )
    list_filter = ("tournament", "group", "status")
    search_fields = ("team__name", "tournament__title")
    readonly_fields = ("created_at", "updated_at")


@admin.register(TournamentStanding)
class TournamentStandingAdmin(admin.ModelAdmin):
    list_display = (
        "team",
        "tournament",
        "position",
        "total_points",
        "total_wins",
        "total_matches",
        "status",
    )
    list_filter = ("tournament", "group", "status")
    search_fields = ("team__name", "tournament__title")
    readonly_fields = ("created_at", "updated_at")