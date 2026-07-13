from rest_framework import serializers

from .models import Book, Author, Category, BorrowRecord, Fine


class AuthorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Author
        fields = ["id", "name", "biography", "birth_date"]


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name", "description"]


class BookSerializer(serializers.ModelSerializer):
    authors = AuthorSerializer(many=True, read_only=True)
    category = CategorySerializer(read_only=True)

    class Meta:
        model = Book
        fields = [
            "id",
            "title",
            "isbn",
            "authors",
            "category",
            "publication_year",
            "total_copies",
            "available_copies",
            "status",
            "created_at",
            "updated_at",
        ]


class FineSerializer(serializers.ModelSerializer):
    class Meta:
        model = Fine
        fields = ["id", "borrow_record", "amount", "days_overdue", "is_paid", "created_at"]


class BorrowRecordSerializer(serializers.ModelSerializer):
    book = BookSerializer(read_only=True)
    fine_amount = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    member = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = BorrowRecord
        fields = [
            "id",
            "book",
            "member",
            "issue_date",
            "due_date",
            "return_date",
            "status",
            "fine_amount",
            "created_at",
            "updated_at",
        ]

    def get_member(self, obj):
        """Return detailed member info only for staff; otherwise return limited identifier."""
        request = self.context.get('request')
        member = getattr(obj, 'member', None)
        if member is None:
            return None
        if request and getattr(request.user, 'is_staff', False):
            # Reuse MemberSerializer to provide full member fields for staff
            from members.serializers import MemberSerializer

            return MemberSerializer(member, context=self.context).data
        # Non-staff: return minimal info (member_id and name)
        return {
            'id': member.pk,
            'member_id': member.member_id,
            'name': member.name,
        }
