from django.conf import settings

from base.models import Notification


def apps_flags(request):
    """Expose flags to templates indicating whether optional apps are installed."""
    installed = set(settings.INSTALLED_APPS)
    notification_count = 0
    if request.user.is_authenticated:
        profile = getattr(request.user, 'member_profile', None)
        if profile is not None:
            notification_count = profile.notifications.filter(status=Notification.NotificationStatus.NEW).count()

    return {
        'has_base_app': 'base' in installed or any(s.endswith('.base') or s == 'base' for s in installed),
        'has_books_app': 'books' in installed or any(s.endswith('.books') or s == 'books' for s in installed),
        'has_members_app': 'members' in installed or any(s.endswith('.members') or s == 'members' for s in installed),
        'notification_count': notification_count,
    }
