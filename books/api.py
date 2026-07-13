from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticatedOrReadOnly

from .models import Book, BorrowRecord
from .serializers import BookSerializer, BorrowRecordSerializer


class BookViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Book.objects.prefetch_related('authors', 'category').order_by('-created_at')
    serializer_class = BookSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]


class BorrowRecordViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = BorrowRecord.objects.select_related('book', 'member').order_by('-issue_date')
    serializer_class = BorrowRecordSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
