from django.db import models
from django.utils.translation import gettext as _


class Notification(models.Model):
    class NotificationStatus(models.TextChoices):
        NEW = 'NEW', _('New')
        READ = 'READ', _('Read')

    recipient = models.ForeignKey(
        'members.Member',
        on_delete=models.CASCADE,
        related_name='notifications',
        verbose_name=_('Recipient'),
    )
    message = models.TextField(verbose_name=_('Message'))
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_('Created At'))
    status = models.CharField(
        max_length=10,
        choices=NotificationStatus.choices,
        default=NotificationStatus.NEW,
        verbose_name=_('Status'),
    )

    class Meta:
        ordering = ['-created_at']
        verbose_name = _('Notification')
        verbose_name_plural = _('Notifications')

    def __str__(self):
        return f"Notification for {self.recipient} - {self.status}"
