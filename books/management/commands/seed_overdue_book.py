from datetime import date, timedelta
from decimal import Decimal
from django.core.management.base import BaseCommand
from django.utils import timezone
from books.models import Book, BorrowRecord, Category, Author
from members.models import Member


class Command(BaseCommand):
    help = 'Seed an overdue book record for testing'

    def handle(self, *args, **options):
        # Create or get a category
        category, _ = Category.objects.get_or_create(
            name='Test Category',
            defaults={'description': 'Category for testing overdue books'}
        )

        # Create or get an author
        author, _ = Author.objects.get_or_create(
            name='Test Author',
            defaults={'biography': 'Author for testing'}
        )

        # Create or get a book
        book, _ = Book.objects.get_or_create(
            isbn='9780123456789',
            defaults={
                'title': 'Overdue Test Book',
                'category': category,
                'publication_year': 2020,
                'total_copies': 3,
                'available_copies': 2,
                'status': True
            }
        )
        if not book.authors.exists():
            book.authors.add(author)

        # Get an existing member or create one
        try:
            member = Member.objects.first()
            if not member:
                # Create a test member if none exists
                from django.contrib.auth.models import User
                user, _ = User.objects.get_or_create(
                    username='testmember',
                    defaults={'email': 'test@example.com'}
                )
                member = Member.objects.create(
                    user=user,
                    name='Test Member',
                    email='test@example.com',
                    phone_number='9999999999',
                    address='Test Address'
                )
        except:
            from django.contrib.auth.models import User
            user, _ = User.objects.get_or_create(
                username='testmember',
                defaults={'email': 'test@example.com'}
            )
            member, _ = Member.objects.get_or_create(
                user=user,
                defaults={
                    'name': 'Test Member',
                    'email': 'test@example.com',
                    'phone_number': '9999999999',
                    'address': 'Test Address'
                }
            )

        # Create an overdue borrow record
        today = date.today()
        issue_date = today - timedelta(days=20)  # 20 days ago
        due_date = today - timedelta(days=5)     # 5 days overdue
        
        borrow_record, created = BorrowRecord.objects.get_or_create(
            book=book,
            member=member,
            issue_date=issue_date,
            defaults={
                'due_date': due_date,
                'return_date': None,
                'status': BorrowRecord.BorrowStatus.OVERDUE,
                'fine_amount': Decimal('50.00')  # 5 days * 10 per day
            }
        )

        if created:
            self.stdout.write(
                self.style.SUCCESS(
                    f'✓ Successfully created overdue book record:\n'
                    f'  Book: {book.title}\n'
                    f'  Member: {member.name}\n'
                    f'  Issue Date: {issue_date}\n'
                    f'  Due Date: {due_date}\n'
                    f'  Days Overdue: {(today - due_date).days}\n'
                    f'  Fine Amount: Rs. {borrow_record.fine_amount}'
                )
            )
        else:
            self.stdout.write(
                self.style.WARNING(
                    f'⚠ Overdue book record already exists:\n'
                    f'  Book: {book.title}\n'
                    f'  Member: {member.name}\n'
                    f'  Status: {borrow_record.status}'
                )
            )
