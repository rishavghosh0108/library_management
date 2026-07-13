from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticatedOrReadOnly

from .models import Member
from .serializers import MemberSerializer


class MemberViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Member.objects.order_by('-created_at')
    serializer_class = MemberSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
