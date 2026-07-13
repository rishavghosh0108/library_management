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
        
        # Get member profile associated with user
        try:
            member = request.user.member_profile
            if not member.is_librarian():
                return redirect("dashboard-page")
        except:
            # If no member profile exists, deny access
            return redirect("login")
        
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
            if not member.is_member():
                return redirect("dashboard-page")
        except:
            # If no member profile exists, deny access
            return redirect("login")
        
        return func(request, *args, **kwargs)

    return wrapped_view