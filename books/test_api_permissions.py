from rest_framework.test import APITestCase, APIClient
from django.contrib.auth.models import User

from .models import Book, BorrowRecord, Category, Author
from members.models import Member
from datetime import date, timedelta


class BorrowRecordAPIPermissionsTests(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(username='apiuser', password='pass')

        # create related objects
        self.member = Member.objects.create(name="BR Test")
        # create required related objects/fields for Book
        category = Category.objects.create(name="API Cat")
        author = Author.objects.create(name="API Author")
        self.book = Book.objects.create(
            title="API Book",
            isbn="0000000000001",
            category=category,
            publication_year=date.today().year,
            total_copies=1,
            available_copies=1,
        )
        self.book.authors.add(author)

        issue = date.today()
        due = issue + timedelta(days=7)
        BorrowRecord.objects.create(book=self.book, member=self.member, issue_date=issue, due_date=due)

    def test_borrow_records_api_is_not_directly_exposed(self):
        resp = self.client.get('/api/borrow-records/')
        self.assertEqual(resp.status_code, 404)

    def test_authenticated_users_still_cannot_hit_borrow_records_api_route(self):
        logged_in = self.client.login(username='apiuser', password='pass')
        self.assertTrue(logged_in)
        resp = self.client.get('/api/borrow-records/')
        self.assertEqual(resp.status_code, 404)
