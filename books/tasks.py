from django.utils import timezone
from celery import shared_task

from .models import BorrowRecord, Fine
from base.models import Notification


@shared_task
def mark_overdue_records():
    today = timezone.localdate()
    # Include records already marked OVERDUE so fines continue to accrue daily.
    overdue_records = BorrowRecord.objects.filter(
        due_date__lt=today,
        status__in=[BorrowRecord.BorrowStatus.BORROWED, BorrowRecord.BorrowStatus.OVERDUE],
    )

    for record in overdue_records:
        old_status = record.status
        new_fine = record.calculate_fine()

        changed = False
        # If still marked as BORROWED and past due, mark as OVERDUE and notify once.
        if old_status == BorrowRecord.BorrowStatus.BORROWED:
            record.status = BorrowRecord.BorrowStatus.OVERDUE
            changed = True

        # Update fine amount if it has changed (so it grows each day).
        if record.fine_amount != new_fine:
            record.fine_amount = new_fine
            changed = True

        if changed:
            record.save()

        # Send notification only when transitioning to OVERDUE (first time).
        if old_status == BorrowRecord.BorrowStatus.BORROWED:
            message = f"Your borrowed book '{record.book.title}' is overdue by {record.days_overdue} day(s). Please return it."
            Notification.objects.get_or_create(
                recipient=record.member,
                message=message,
                defaults={'status': Notification.NotificationStatus.NEW},
            )
