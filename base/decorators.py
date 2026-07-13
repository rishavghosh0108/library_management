from functools import wraps

from django.shortcuts import redirect


def login_required(func):
    @wraps(func)
    def wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect("login")
        return func(request, *args, **kwargs)

    return wrapped_view


def librarian_required(func):
    """Decorator to check if user is a librarian"""
    @wraps(func)
    def wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect("login")
        # Allow Django staff/superuser accounts (created via admin/createsuperuser)
        if getattr(request.user, 'is_staff', False) or getattr(request.user, 'is_superuser', False):
            return func(request, *args, **kwargs)

        # Get member profile associated with user
        try:
            member = request.user.member_profile
        except AttributeError:
            # No member profile — deny access for non-staff users
            return redirect("dashboard-page")

        if not member.is_librarian():
            return redirect("dashboard-page")
        
        return func(request, *args, **kwargs)

    return wrapped_view


def member_required(func):
    """Decorator to check if user is a member"""
    @wraps(func)
    def wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect("login")
        # Get member profile associated with user
        try:
            member = request.user.member_profile
        except AttributeError:
            # No member profile — deny access
            return redirect("dashboard-page")

        if not member.is_member():
            return redirect("dashboard-page")
        
        return func(request, *args, **kwargs)

    return wrapped_view