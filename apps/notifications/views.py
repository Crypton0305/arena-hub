"""Views for ArenaHub notifications."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models import Count, Q
from django.http import JsonResponse, HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from apps.notifications.models import Notification
from apps.organizations.models import OrganizationMembership


def _is_org_staff(user, organization=None):
    """Check if user is organization staff/manager."""
    if not user.is_authenticated:
        return False
    if user.is_staff:
        return True
    # Check org membership
    if organization:
        return OrganizationMembership.objects.filter(
            organization=organization,
            user=user,
            role__in=OrganizationMembership.MANAGER_ROLES,
        ).exists()
    return False


@login_required
def inbox(request):
    """User inbox showing unread notifications count and list."""
    user = request.user
    notifications = Notification.objects.filter(
        recipient=user
    ).select_related().order_by("-created_at")

    unread_count = notifications.filter(is_read=False).count()

    context = {
        "notifications": notifications[:50],  # Limit to last 50
        "unread_count": unread_count,
    }
    return render(request, "notifications/inbox.html", context)


@login_required
@require_http_methods(["POST"])
def mark_as_read(request, notification_id):
    """Mark a single notification as read."""
    notification = get_object_or_404(
        Notification, pk=notification_id, recipient=request.user
    )
    notification.is_read = True
    notification.save()
    messages.success(request, "Notification marked as read.")
    return JsonResponse({"status": "success", "is_read": True})


@login_required
@require_http_methods(["POST"])
def mark_all_as_read(request):
    """Mark all notifications as read for the user."""
    Notification.objects.filter(recipient=request.user, is_read=False).update(
        is_read=True
    )
    messages.success(request, "All notifications marked as read.")
    return JsonResponse({"status": "success"})


@login_required
def announcement_list(request, tournament_slug):
    """Tournament announcement board for authorized staff."""
    from apps.tournaments.models import Tournament

    tournament = get_object_or_404(Tournament, slug=tournament_slug)

    # Check permissions: org staff only
    if not _is_org_staff(request.user, tournament.organization):
        messages.error(request, "You need organizer access to view announcements.")
        return redirect("matches:match_list", tournament_slug=tournament_slug)

    announcements = Notification.objects.filter(
        type="announcement",
        link__contains=tournament_slug,
    ).order_by("-created_at")

    context = {
        "tournament": tournament,
        "announcements": announcements,
    }
    return render(request, "notifications/announcement_list.html", context)


@login_required
@user_passes_test(lambda u: _is_org_staff(u), login_url="core:home")
def announcement_create(request, tournament_slug):
    """Create a new tournament announcement."""
    from apps.tournaments.models import Tournament

    tournament = get_object_or_404(Tournament, slug=tournament_slug)

    if request.method == "POST":
        title = request.POST.get("title")
        message = request.POST.get("message")
        link = request.POST.get("link", "")

        if title and message:
            Notification.objects.create(
                recipient=None,  # Announcements are broadcast
                type="announcement",
                title=title,
                message=message,
                link=link if link else None,
                created_by=request.user if hasattr(Notification, "created_by") else None,
            )
            messages.success(request, "Announcement created successfully.")
            return redirect("notifications:announcement_list", tournament_slug=tournament_slug)
    else:
        # Check existing announcements count for form
        from apps.notifications.models import Notification
        count = Notification.objects.filter(
            type="announcement",
            link__contains=tournament_slug,
        ).count()

    context = {
        "tournament": tournament,
        "announcement_count": count,
    }
    return render(request, "notifications/announcement_form.html", context)


@login_required
@user_passes_test(lambda u: _is_org_staff(u), login_url="core:home")
def announcement_edit(request, tournament_slug, notification_id):
    """Edit an existing announcement."""
    from apps.tournaments.models import Tournament

    tournament = get_object_or_404(Tournament, slug=tournament_slug)
    notification = get_object_or_404(
        Notification,
        pk=notification_id,
        type="announcement",
        link__contains=tournament_slug,
    )

    # Security: only creator or org staff can edit
    if notification.created_by_id != request.user.pk and not _is_org_staff(
        request.user, tournament.organization
    ):
        messages.error(request, "You don't have permission to edit this announcement.")
        return redirect("notifications:announcement_list", tournament_slug=tournament_slug)

    if request.method == "POST":
        title = request.POST.get("title")
        message = request.POST.get("message")
        link = request.POST.get("link", "")

        if title and message:
            notification.title = title
            notification.message = message
            notification.link = link if link else None
            notification.save()
            messages.success(request, "Announcement updated successfully.")
            return redirect("notifications:announcement_list", tournament_slug=tournament_slug)

    context = {
        "tournament": tournament,
        "notification": notification,
    }
    return render(request, "notifications/announcement_form.html", context)


@login_required
@user_passes_test(lambda u: _is_org_staff(u), login_url="core:home")
def announcement_delete(request, tournament_slug, notification_id):
    """Delete an announcement."""
    from apps.tournaments.models import Tournament

    tournament = get_object_or_404(Tournament, slug=tournament_slug)
    notification = get_object_or_404(
        Notification,
        pk=notification_id,
        type="announcement",
        link__contains=tournament_slug,
    )

    # Security: only creator or org staff can delete
    if notification.created_by_id != request.user.pk and not _is_org_staff(
        request.user, tournament.organization
    ):
        messages.error(request, "You don't have permission to delete this announcement.")
        return redirect("notifications:announcement_list", tournament_slug=tournament_slug)

    if request.method == "POST":
        notification.delete()
        messages.success(request, "Announcement deleted successfully.")
        return redirect("notifications:announcement_list", tournament_slug=tournament_slug)

    context = {
        "tournament": tournament,
        "notification": notification,
    }
    return render(request, "notifications/announcement_confirm_delete.html", context)