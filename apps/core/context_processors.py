"""Context processors for ArenaHub."""

from django.contrib.auth import get_user_model

User = get_user_model()


def unread_notifications_count(request):
    """Return unread notification count for navbar badge."""
    if request.user.is_authenticated:
        return {
            "unread_notifications": request.user.notifications.filter(
                is_read=False
            ).count(),
        }
    return {"unread_notifications": 0}