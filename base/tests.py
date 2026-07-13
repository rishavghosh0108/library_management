from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse

from base.models import Notification
from books.models import Author, Book, BorrowRecord, Category, Fine
from members.models import Member


class DashboardStatsApiTests(TestCase):
    def setUp(self):
        self.author = Author.objects.create(name="Jane Austen", biography="Fiction author")
        self.category = Category.objects.create(name="Fiction", description="Fiction books")

        self.book_one = Book.objects.create(
            title="Pride and Prejudice",
            isbn="9780000000001",
            category=self.category,
            publication_year=1813,
            total_copies=2,
            available_copies=1,
        )
        self.book_one.authors.add(self.author)
        self.book_two = Book.objects.create(
            title="Emma",
            isbn="9780000000002",
            category=self.category,
            publication_year=1815,
            total_copies=1,
            available_copies=1,
        )
        self.book_two.authors.add(self.author)

        self.member_one = Member.objects.create()
        self.member_two = Member.objects.create()

        self.borrowed_record = BorrowRecord.objects.create(
            book=self.book_one,
            member=self.member_one,
            issue_date=date.today() - timedelta(days=3),
            due_date=date.today() + timedelta(days=2),
            fine_amount=0,
            status=BorrowRecord.BorrowStatus.BORROWED,
        )
        self.overdue_record = BorrowRecord.objects.create(
            book=self.book_two,
            member=self.member_two,
            issue_date=date.today() - timedelta(days=12),
            due_date=date.today() - timedelta(days=2),
            fine_amount=0,
            status=BorrowRecord.BorrowStatus.OVERDUE,
        )
        Fine.objects.create(
            borrow_record=self.overdue_record,
            amount=15.50,
            days_overdue=2,
            is_paid=True,
        )

    def test_dashboard_metrics_endpoint_returns_expected_values(self):
        # Only staff users should be able to retrieve global metrics via API.
        user = get_user_model().objects.create_user(username="metricsuser", password="secret123", is_staff=True)
        self.client.force_login(user)

        response = self.client.get("/api/dashboard-metrics/")

        self.assertEqual(response.status_code, 200)
        payload = response.json()

        self.assertEqual(payload["total_books"], 2)
        self.assertEqual(payload["total_members"], 2)
        self.assertEqual(payload["books_issued"], 2)
        self.assertEqual(payload["overdue_books"], 1)
        self.assertEqual(payload["books_available"], 0)
        self.assertEqual(payload["fine_collected"], 15.5)

    def test_dashboard_page_displays_summary_cards_and_table(self):
        user = get_user_model().objects.create_user(username="dashboarduser", password="secret123")
        self.client.force_login(user)

        response = self.client.get(reverse("dashboard-page"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Total Books")
        self.assertContains(response, "Total Members")
        self.assertContains(response, "Books Issued")
        self.assertContains(response, "Books Available")
        self.assertContains(response, "Overdue Books")
        self.assertContains(response, "Total Fine Amount")

    def test_dashboard_page_provides_monthly_book_issue_chart_data(self):
        user = get_user_model().objects.create_user(username="chartuser", password="secret123")
        self.client.force_login(user)

        response = self.client.get(reverse("dashboard-page"))

        self.assertEqual(response.status_code, 200)
        self.assertIn("monthly_issue_data", response.context)
        self.assertEqual(len(response.context["monthly_issue_data"]["labels"]), 6)
        self.assertGreaterEqual(sum(response.context["monthly_issue_data"]["data"]), 1)

    def test_individual_metric_endpoints(self):
        # Require staff user for individual metric endpoints
        user = get_user_model().objects.create_user(username="metricendpointsuser", password="secret123", is_staff=True)
        self.client.force_login(user)

        total_books_response = self.client.get("/api/total-books/")
        total_members_response = self.client.get("/api/total-members/")
        issued_response = self.client.get("/api/books-issued/")
        overdue_response = self.client.get("/api/overdue-books/")
        available_response = self.client.get("/api/books-available/")
        fine_response = self.client.get("/api/fine-collected/")

        self.assertEqual(total_books_response.status_code, 200)
        self.assertEqual(total_members_response.status_code, 200)
        self.assertEqual(issued_response.status_code, 200)
        self.assertEqual(overdue_response.status_code, 200)
        self.assertEqual(available_response.status_code, 200)
        self.assertEqual(fine_response.status_code, 200)

        self.assertEqual(total_books_response.json()["total_books"], 2)
        self.assertEqual(total_members_response.json()["total_members"], 2)
        self.assertEqual(issued_response.json()["books_issued"], 2)
        self.assertEqual(overdue_response.json()["overdue_books"], 1)
        self.assertEqual(available_response.json()["books_available"], 0)
        self.assertEqual(fine_response.json()["fine_collected"], 15.5)

    def test_dashboard_page_populates_cache_for_metrics(self):
        user = get_user_model().objects.create_user(username="cacheuser", password="secret123")
        self.client.force_login(user)

        cache.clear()
        response = self.client.get(reverse("dashboard-page"))

        self.assertEqual(response.status_code, 200)
        self.assertIsNotNone(cache.get("dashboard_metrics:librarian"))

    def test_dashboard_page_stores_individual_metrics_in_cache(self):
        user = get_user_model().objects.create_user(username="metriccacheuser", password="secret123")
        self.client.force_login(user)

        cache.clear()
        response = self.client.get(reverse("dashboard-page"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(cache.get("dashboard_metrics:librarian:total_books"), response.context["total_books"])
        self.assertEqual(cache.get("dashboard_metrics:librarian:total_members"), response.context["total_members"])
        self.assertEqual(cache.get("dashboard_metrics:librarian:books_issued"), response.context["books_issued"])
        self.assertEqual(cache.get("dashboard_metrics:librarian:overdue_books"), response.context["overdue_books"])
        self.assertEqual(cache.get("dashboard_metrics:librarian:books_available"), response.context["books_available"])
        self.assertEqual(cache.get("dashboard_metrics:librarian:total_fine"), response.context["total_fine"])

    def test_login_url_name_resolves(self):
        self.assertEqual(reverse("login"), "/login/")
        self.assertEqual(reverse("signup"), "/register/")

    def test_dashboard_metrics_api_requires_authentication(self):
        response = self.client.get(reverse("dashboard-metrics-api"))

        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse("login"))

    def test_login_and_register_pages_remain_public(self):
        login_response = self.client.get(reverse("login"))
        register_response = self.client.get(reverse("signup"))

        self.assertEqual(login_response.status_code, 200)
        self.assertEqual(register_response.status_code, 200)


class LoginTests(TestCase):
    def test_signup_post_with_selected_role_creates_member_profile(self):
        response = self.client.post(
            reverse("signup"),
            {
                "username": "newlibrarian",
                "first_name": "Libby",
                "last_name": "Smith",
                "email": "librarian@example.com",
                "phone_number": "1234567890",
                "address": "123 Library Lane",
                "password1": "secret123",
                "password2": "secret123",
                "role": Member.UserRole.LIBRARIAN,
            },
            follow=True,
        )

        self.assertEqual(response.status_code, 200)
        self.assertRedirects(response, reverse("dashboard-page"))

        user = get_user_model().objects.get(username="newlibrarian")
        member = Member.objects.get(user=user)
        self.assertEqual(member.role, Member.UserRole.LIBRARIAN)
        self.assertEqual(member.name, "Libby Smith")
        self.assertEqual(member.phone_number, "1234567890")
        self.assertEqual(member.address, "123 Library Lane")
        self.assertTrue(user.is_staff)

    def test_login_post_with_valid_credentials_redirects_to_dashboard(self):
        user = get_user_model().objects.create_user(username="tester", password="secret123")

        response = self.client.post(
            reverse("login"),
            {"username": user.username, "password": "secret123"},
            follow=True,
        )

        self.assertEqual(response.status_code, 200)
        self.assertRedirects(response, reverse("dashboard-page"))
        self.assertTrue(response.wsgi_request.user.is_authenticated)

    def test_authenticated_user_is_redirected_from_login_page(self):
        user = get_user_model().objects.create_user(username="loggedin", password="secret123")
        self.client.force_login(user)

        response = self.client.get(reverse("login"))

        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse("dashboard-page"))

    def test_authenticated_user_is_redirected_from_register_page(self):
        user = get_user_model().objects.create_user(username="signupuser", password="secret123")
        self.client.force_login(user)

        response = self.client.get(reverse("signup"))

        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse("dashboard-page"))


class LogoutTests(TestCase):
    def test_logout_view_logs_user_out_and_redirects_to_login(self):
        user = get_user_model().objects.create_user(username="tester", password="secret123")
        self.client.force_login(user)

        response = self.client.get(reverse("logout"))

        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse("login"))
        self.assertNotIn("_auth_user_id", self.client.session)


class ReportsAndNotificationsTests(TestCase):
    def setUp(self):
        self.author = Author.objects.create(name="Jane Austen", biography="Fiction author")
        self.category = Category.objects.create(name="Fiction", description="Fiction books")
        self.book = Book.objects.create(
            title="Pride and Prejudice",
            isbn="9780000000001",
            category=self.category,
            publication_year=1813,
            total_copies=2,
            available_copies=1,
        )
        self.book.authors.add(self.author)
        self.member = Member.objects.create()
        self.borrow_record = BorrowRecord.objects.create(
            book=self.book,
            member=self.member,
            issue_date=date.today() - timedelta(days=12),
            due_date=date.today() - timedelta(days=2),
            fine_amount=0,
            status=BorrowRecord.BorrowStatus.BORROWED,
        )
        # Ensure the record is left in a stale BORROWED state for the overdue task
        BorrowRecord.objects.filter(pk=self.borrow_record.pk).update(
            status=BorrowRecord.BorrowStatus.BORROWED
        )
        self.borrow_record.refresh_from_db()

    def test_reports_page_accessible(self):
        user = get_user_model().objects.create_user(username="reportuser", password="secret123")
        self.client.force_login(user)

        response = self.client.get(reverse("reports-page"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Reports")
        self.assertContains(response, "Top 10 Most Borrowed Books")

    def test_mark_overdue_records_creates_notification(self):
        from books.tasks import mark_overdue_records

        mark_overdue_records()

        notifications = Notification.objects.filter(recipient=self.member)
        self.assertEqual(notifications.count(), 1)
        notification = notifications.first()
        self.assertEqual(notification.status, Notification.NotificationStatus.NEW)
        self.assertIn("overdue", notification.message.lower())

    def test_notification_list_for_member(self):
        notification = Notification.objects.create(
            recipient=self.member,
            message="Test overdue notification",
            status=Notification.NotificationStatus.NEW,
        )
        user = get_user_model().objects.create_user(username="memberuser", password="secret123")
        self.member.user = user
        self.member.save()
        self.client.force_login(user)

        response = self.client.get(reverse("notifications-list"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Test overdue notification")

    def test_notification_mark_read(self):
        notification = Notification.objects.create(
            recipient=self.member,
            message="Test overdue notification",
            status=Notification.NotificationStatus.NEW,
        )
        user = get_user_model().objects.create_user(username="memberuser", password="secret123")
        self.member.user = user
        self.member.save()
        self.client.force_login(user)

        response = self.client.get(reverse("notification-read", args=[notification.pk]))

        self.assertEqual(response.status_code, 302)
        notification.refresh_from_db()
        self.assertEqual(notification.status, Notification.NotificationStatus.READ)
