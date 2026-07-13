from django.urls import path
from base import views

urlpatterns = [
    path("login/", views.login_user, name="login"),
    path("logout/", views.logout_user, name="logout"),
    path("register/", views.register_user, name="signup"),
    path("", views.home, name="dashboard-page"),
    path("api/dashboard-metrics/", views.dashboard_metrics_api, name="dashboard-metrics-api"),
    path("api/total-books/", views.total_books_api, name="total-books-api"),
    path("api/total-members/", views.total_members_api, name="total-members-api"),
    path("api/books-issued/", views.books_issued_api, name="books-issued-api"),
    path("api/overdue-books/", views.overdue_books_api, name="overdue-books-api"),
    path("api/books-available/", views.books_available_api, name="books-available-api"),
    path("api/fine-collected/", views.fine_collected_api, name="fine-collected-api"),
    path("api/books-by-category/", views.books_by_category_api, name="books-by-category-api"),
    path("reports/", views.reports_page, name="reports-page"),
    path("notifications/", views.notification_list, name="notifications-list"),
    path("notifications/<int:pk>/read/", views.mark_notification_read, name="notification-read"),
    path("api/notifications/", views.notifications_api, name="notifications-api"),
]
