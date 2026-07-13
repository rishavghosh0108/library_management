from datetime import date, timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .forms import BookForm
from .models import Author, Book, Category, BorrowRecord, Fine
from members.models import Member


class BorrowReturnTests(TestCase):
	def setUp(self):
		self.author = Author.objects.create(name="Test Author")
		self.category = Category.objects.create(name="Test Cat")
		self.book = Book.objects.create(
			title="Test Book",
			isbn="1234567890123",
			category=self.category,
			publication_year=2000,
			total_copies=2,
			available_copies=2,
		)
		self.book.authors.add(self.author)
		self.member = Member.objects.create(name="Member One")

	def test_book_form_rejects_available_copies_greater_than_total(self):
		form = BookForm(data={
			"title": "Invalid Book",
			"isbn": "9999999999999",
			"authors": [self.author.id],
			"category": self.category.id,
			"publication_year": 2020,
			"total_copies": 1,
			"available_copies": 2,
			"status": True,
		})

		self.assertFalse(form.is_valid())
		self.assertIn("Available copies cannot exceed total copies.", form.errors["available_copies"][0])

	def test_book_form_rejects_duplicate_isbn(self):
		Book.objects.create(
			title="Existing Book",
			isbn="1111111111111",
			category=self.category,
			publication_year=2021,
			total_copies=1,
			available_copies=1,
		)

		form = BookForm(data={
			"title": "Duplicate ISBN Book",
			"isbn": "1111111111111",
			"authors": [self.author.id],
			"category": self.category.id,
			"publication_year": 2022,
			"total_copies": 1,
			"available_copies": 1,
			"status": True,
		})

		self.assertFalse(form.is_valid())
		self.assertIn("ISBN must be unique.", form.errors["isbn"][0])

	def test_issue_reduces_available_copies(self):
		record = BorrowRecord.objects.create(
			book=self.book,
			member=self.member,
			issue_date=date.today(),
			due_date=date.today() + timedelta(days=7),
		)

		self.book.refresh_from_db()
		self.assertEqual(self.book.available_copies, 1)
		self.assertEqual(record.status, BorrowRecord.BorrowStatus.BORROWED)

	def test_return_updates_status_and_calculates_fine(self):
		# Issue with due date in the past to generate fine
		issue = date.today() - timedelta(days=10)
		due = date.today() - timedelta(days=5)
		record = BorrowRecord.objects.create(
			book=self.book,
			member=self.member,
			issue_date=issue,
			due_date=due,
		)

		# Return now
		record.return_date = date.today()
		record.save()

		record.refresh_from_db()
		self.book.refresh_from_db()

		self.assertEqual(record.status, BorrowRecord.BorrowStatus.RETURNED)
		self.assertGreater(record.fine_amount, 0)
		# Fine created
		fines = Fine.objects.filter(borrow_record=record)
		self.assertTrue(fines.exists())
		# Available copies restored to initial count (2)
		self.assertEqual(self.book.available_copies, 2)

	def test_status_reflects_zero_available_copies(self):
		self.book.available_copies = 1
		self.book.save(update_fields=['available_copies'])

		BorrowRecord.objects.create(
			book=self.book,
			member=self.member,
			issue_date=date.today(),
			due_date=date.today() + timedelta(days=7),
		)

		self.book.refresh_from_db()
		self.assertEqual(self.book.available_copies, 0)
		self.assertFalse(self.book.status)

	def test_author_edit_shows_validation_errors_for_short_name(self):
		user = User.objects.create_user(username="librarian", password="secret123")
		Member.objects.create(user=user, role=Member.UserRole.LIBRARIAN, name="Librarian")
		author = Author.objects.create(name="Existing Author")
		self.client.force_login(user)
		response = self.client.post(
			reverse("authors-edit", args=[author.pk]),
			{"name": "AB", "biography": "", "birth_date": ""},
		)

		self.assertEqual(response.status_code, 200)
		self.assertContains(response, "Name must be at least 3 characters long.")

	def test_increasing_total_copies_increases_available_copies_when_not_explicitly_changed(self):
		self.book.total_copies = 2
		self.book.available_copies = 1
		self.book.save(update_fields=['total_copies', 'available_copies'])

		self.book.total_copies = 4
		self.book.available_copies = 1
		self.book.save(update_fields=['total_copies', 'available_copies'])

		self.book.refresh_from_db()
		self.assertEqual(self.book.available_copies, 3)

	def test_author_list_shows_management_actions_only_for_librarians(self):
		author = Author.objects.create(name="Jane Austen", biography="British novelist")

		member_user = User.objects.create_user(username="member_author", password="secret123")
		Member.objects.create(user=member_user, role=Member.UserRole.MEMBER, name="Member Author")
		self.client.force_login(member_user)
		member_response = self.client.get(reverse("authors-list"))

		self.assertEqual(member_response.status_code, 200)
		self.assertContains(member_response, author.name)
		self.assertNotContains(member_response, "+ Create")
		self.assertNotContains(member_response, "Delete")

		librarian_user = User.objects.create_user(username="librarian_author", password="secret123")
		Member.objects.create(user=librarian_user, role=Member.UserRole.LIBRARIAN, name="Librarian Author")
		self.client.force_login(librarian_user)
		librarian_response = self.client.get(reverse("authors-list"))

		self.assertEqual(librarian_response.status_code, 200)
		self.assertContains(librarian_response, "+ Create")
		self.assertContains(librarian_response, "Delete")

	def test_books_list_shows_management_actions_only_for_librarians(self):
		book = Book.objects.create(
			title="The Hobbit",
			isbn="9780007522903",
			category=self.category,
			publication_year=1937,
			total_copies=3,
			available_copies=3,
		)
		book.authors.add(self.author)

		member_user = User.objects.create_user(username="member_books", password="secret123")
		Member.objects.create(user=member_user, role=Member.UserRole.MEMBER, name="Member Books")
		self.client.force_login(member_user)
		member_response = self.client.get(reverse("books-list"))

		self.assertEqual(member_response.status_code, 200)
		self.assertContains(member_response, book.title)
		self.assertNotContains(member_response, "+ Create")
		self.assertNotContains(member_response, "Delete")

		librarian_user = User.objects.create_user(username="librarian_books", password="secret123")
		Member.objects.create(user=librarian_user, role=Member.UserRole.LIBRARIAN, name="Librarian Books")
		self.client.force_login(librarian_user)
		librarian_response = self.client.get(reverse("books-list"))

		self.assertEqual(librarian_response.status_code, 200)
		self.assertContains(librarian_response, "+ Create")
		self.assertContains(librarian_response, "Delete")

	def test_category_list_shows_management_actions_only_for_librarians(self):
		category = Category.objects.create(name="Fiction", description="Fiction books")

		member_user = User.objects.create_user(username="member", password="secret123")
		Member.objects.create(user=member_user, role=Member.UserRole.MEMBER, name="Member One")
		self.client.force_login(member_user)
		member_response = self.client.get(reverse("categories-list"))

		self.assertEqual(member_response.status_code, 200)
		self.assertContains(member_response, category.name)
		self.assertNotContains(member_response, "+ Create")
		self.assertNotContains(member_response, "Delete")

		librarian_user = User.objects.create_user(username="librarian", password="secret123")
		Member.objects.create(user=librarian_user, role=Member.UserRole.LIBRARIAN, name="Librarian One")
		self.client.force_login(librarian_user)
		librarian_response = self.client.get(reverse("categories-list"))

		self.assertEqual(librarian_response.status_code, 200)
		self.assertContains(librarian_response, "+ Create")
		self.assertContains(librarian_response, "Delete")

	def test_borrow_records_menu_shows_only_for_librarians(self):
		member_user = User.objects.create_user(username="member_menu", password="secret123")
		Member.objects.create(user=member_user, role=Member.UserRole.MEMBER, name="Member Menu")
		self.client.force_login(member_user)
		member_response = self.client.get(reverse("books-list"))

		self.assertEqual(member_response.status_code, 200)
		self.assertNotContains(member_response, reverse("borrow-records-list"))

		librarian_user = User.objects.create_user(username="librarian_menu", password="secret123")
		Member.objects.create(user=librarian_user, role=Member.UserRole.LIBRARIAN, name="Librarian Menu")
		self.client.force_login(librarian_user)
		librarian_response = self.client.get(reverse("books-list"))

		self.assertEqual(librarian_response.status_code, 200)
		self.assertContains(librarian_response, reverse("borrow-records-list"))

	def test_borrow_records_list_paginates_10_per_page_and_omits_filter_button(self):
		librarian_user = User.objects.create_user(username="librarian_pagination", password="secret123")
		Member.objects.create(user=librarian_user, role=Member.UserRole.LIBRARIAN, name="Librarian Pagination")
		self.client.force_login(librarian_user)

		for index in range(11):
			member = Member.objects.create(
				name=f"Member {index}",
				email=f"member{index}@example.com",
			)
			book = Book.objects.create(
				title=f"Paginated Book {index}",
				isbn=str(1000000000000 + index),
				category=self.category,
				publication_year=2000 + index,
				total_copies=1,
				available_copies=1,
			)
			book.authors.add(self.author)
			BorrowRecord.objects.create(
				book=book,
				member=member,
				issue_date=date.today() - timedelta(days=index),
				due_date=date.today() + timedelta(days=7 - index),
			)

		response = self.client.get(reverse("borrow-records-list"))

		self.assertEqual(response.status_code, 200)
		self.assertEqual(response.context["borrow_records"].paginator.per_page, 10)
		self.assertEqual(len(response.context["borrow_records"]), 10)
		self.assertNotContains(response, "Filter")
