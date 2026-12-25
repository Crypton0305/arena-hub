"""URL routing for the analytics application."""

from django.urls import path

from apps.analytics.views import (
    dashboard,
    audit_log,
    csv_export,
    kpi_refresh,
)

app_name = "analytics"

urlpatterns = [
    # Dashboard
    path("", dashboard, name="dashboard"),
    # Audit log
    path("audit-log/", audit_log, name="audit_log"),
    # CSV exports
    path(
        "csv-export/<str:export_type>/",
        csv_export,
        name="csv_export",
    ),
    # KPI refresh (AJAX)
    path("kpi-refresh/", kpi_refresh, name="kpi_refresh"),
]