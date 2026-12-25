"""URL routing for the accounts application."""

from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    # Authentication
    path("login/", views.login_view, name="login"),
    path("register/", views.register_view, name="register"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("suspended/", views.suspended_view, name="suspended"),
    # Dashboard & profile
    path("dashboard/", views.dashboard_view, name="dashboard"),
    path("profile/", views.profile_detail_view, name="profile"),
    path("profile/edit/", views.profile_edit_view, name="profile_edit"),
    path("game-ids/add/", views.game_id_add_view, name="game_id_add"),
    path("game-ids/<int:pk>/delete/", views.game_id_delete_view, name="game_id_delete"),
    # Email verification
    path("verify-email/<str:token>/", views.verify_email_view, name="verify_email"),
    path("resend-verification/", views.resend_verification_view, name="resend_verification"),
    # Password management (Django built-ins with branded templates)
    path(
        "password-change/",
        auth_views.PasswordChangeView.as_view(
            template_name="registration/password_change_form.html",
            success_url="/accounts/password-change/done/",
        ),
        name="password_change",
    ),
    path(
        "password-change/done/",
        auth_views.PasswordChangeDoneView.as_view(
            template_name="registration/password_change_done.html"
        ),
        name="password_change_done",
    ),
    path(
        "password-reset/",
        auth_views.PasswordResetView.as_view(
            template_name="registration/password_reset_form.html",
            email_template_name="registration/password_reset_email.html",
            subject_template_name="registration/password_reset_subject.txt",
            success_url="/accounts/password-reset/done/",
        ),
        name="password_reset",
    ),
    path(
        "password-reset/done/",
        auth_views.PasswordResetDoneView.as_view(
            template_name="registration/password_reset_done.html"
        ),
        name="password_reset_done",
    ),
    path(
        "password-reset/confirm/<uidb64>/<token>/",
        auth_views.PasswordResetConfirmView.as_view(
            template_name="registration/password_reset_confirm.html",
            success_url="/accounts/password-reset/complete/",
        ),
        name="password_reset_confirm",
    ),
    path(
        "password-reset/complete/",
        auth_views.PasswordResetCompleteView.as_view(
            template_name="registration/password_reset_complete.html"
        ),
        name="password_reset_complete",
    ),
    # Organizer access
    path("become-organizer/", views.organizer_apply_view, name="organizer_apply"),
    path("organizer/dashboard/", views.organizer_dashboard_view, name="organizer_dashboard"),
    path("org/<slug:slug>/manage/", views.organization_manage_view, name="organization_manage"),
    path("org/<slug:slug>/members/add/", views.member_add_view, name="member_add"),
    path("org/<slug:slug>/members/<int:pk>/update/", views.member_update_view, name="member_update"),
    path("org/<slug:slug>/members/<int:pk>/remove/", views.member_remove_view, name="member_remove"),
    # Platform administrator panel
    path("admin-panel/", views.admin_panel_view, name="admin_panel"),
    path("admin-panel/applications/", views.admin_applications_view, name="admin_applications"),
    path("admin-panel/users/", views.admin_users_view, name="admin_users"),
    path("admin-panel/users/<int:pk>/", views.admin_user_detail_view, name="admin_user_detail"),
    path("admin-panel/users/<int:pk>/suspend/", views.admin_user_suspend_view, name="admin_user_suspend"),
]
