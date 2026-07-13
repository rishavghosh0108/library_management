from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from config.permissions import IsStaffOrSelf, IsSuperAdmin

from .models import Member
from .serializers import MemberSerializer


class MemberViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Member.objects.order_by('-created_at')
    serializer_class = MemberSerializer
    # Superadmins can access all records; staff and self-owned records remain allowed.
    permission_classes = [IsAuthenticated, IsSuperAdmin | IsStaffOrSelf]

    def get_queryset(self):
        user = getattr(self.request, 'user', None)
        qs = Member.objects.order_by('-created_at')
        if user is None or not user.is_authenticated:
            return Member.objects.none()
        return qs
