"""Centralized URL configuration for the ArenaHub platform."""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

admin.site.site_header = "ArenaHub Administration"
admin.site.site_title = "ArenaHub Admin Portal"
admin.site.index_title = "Welcome to ArenaHub Platform Administration"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("apps.accounts.urls")),
    path("organizations/", include("apps.organizations.urls")),
    path("games/", include("apps.games.urls")),
    path("teams/", include("apps.teams.urls")),
    path("tournaments/", include("apps.tournaments.urls")),
    path("registrations/", include("apps.registrations.urls")),
    path("matches/", include("apps.matches.urls")),
    path("scoring/", include("apps.scoring.urls")),
    path("notifications/", include("apps.notifications.urls")),
    path("", include("apps.core.urls")),
]

# Custom error handlers (active when DEBUG=False)
handler400 = "apps.core.views.error_400"
handler403 = "apps.core.views.error_403"
handler404 = "apps.core.views.error_404"
handler500 = "apps.core.views.error_500"

# Serve uploaded media files locally during development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
