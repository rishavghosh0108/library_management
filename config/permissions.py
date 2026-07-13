from rest_framework import permissions


class IsSuperAdmin(permissions.BasePermission):
    """Restrict access to super administrators only."""

    message = 'Only super administrators can access this resource.'

    def has_permission(self, request, view):
        user = getattr(request, 'user', None)
        return bool(user and user.is_authenticated and getattr(user, 'is_superuser', False))

    def has_object_permission(self, request, view, obj):
        return self.has_permission(request, view)


class IsStaffOrSelf(permissions.BasePermission):
    """Allow access if user is staff or superuser, or access is to their own object.

    Intended for Member and BorrowRecord viewsets: staff and superusers can access all
    objects; non-staff may access only objects tied to their member_profile.
    """

    def has_permission(self, request, view):
        # Require authentication for all operations (viewsets already use IsAuthenticated)
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request, view, obj):
        # Superuser and staff can access everything
        if getattr(request.user, 'is_superuser', False) or getattr(request.user, 'is_staff', False):
            return True

        # For Member objects, compare PKs
        member_profile = getattr(request.user, 'member_profile', None)
        if member_profile is None:
            return False

        # If object is a Member instance
        try:
            if hasattr(obj, 'pk') and obj.__class__.__name__ == 'Member':
                return obj.pk == member_profile.pk
        except Exception:
            pass

        # If object has a `member` attribute (BorrowRecord), compare
        member = getattr(obj, 'member', None)
        if member is not None:
            return member.pk == member_profile.pk

        return False
