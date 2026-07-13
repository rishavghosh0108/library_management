from django.utils import timezone
from celery import shared_task

from .models import BorrowRecord, Fine
from base.models import Notification


@shared_task
def mark_overdue_records():
    today = timezone.localdate()
    overdue_records = BorrowRecord.objects.filter(
        status=BorrowRecord.BorrowStatus.BORROWED,
        due_date__lt=today,
    )
    for record in overdue_records:
        record.status = BorrowRecord.BorrowStatus.OVERDUE
        record.fine_amount = record.calculate_fine()
        record.save()

        message = f"Your borrowed book '{record.book.title}' is overdue by {record.days_overdue} day(s). Please return it."
        Notification.objects.get_or_create(
            recipient=record.member,
            message=message,
            defaults={'status': Notification.NotificationStatus.NEW},
        )
