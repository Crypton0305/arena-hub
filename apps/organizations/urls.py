"""URL routing for the organizations application."""

from django.urls import path

from . import views

app_name = "organizations"

urlpatterns = [
    # Management (must precede the public <slug> route)
    path("my/", views.my_organizations_view, name="my"),
    path("new/", views.organization_create_view, name="create"),
    path("<slug:slug>/edit/", views.organization_edit_view, name="edit"),
    path("<slug:slug>/invite/", views.organization_invite_view, name="invite"),
    path("<slug:slug>/invite/<int:pk>/cancel/", views.organization_invite_cancel_view, name="invite_cancel"),
    path("<slug:slug>/verify/", views.organization_verify_view, name="verify"),
    path("invitations/<int:pk>/respond/", views.organization_invite_respond_view, name="invite_respond"),
    # Public directory (preview data)
    path("", views.organization_list, name="list"),
    path("<slug:slug>/", views.organization_detail, name="detail"),
]
