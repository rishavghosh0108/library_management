from datetime import date

from django.contrib.auth.models import User
from django.db import models
from django.utils.translation import gettext_lazy as _
from config.models import BaseModel


class Member(BaseModel):
    class UserRole(models.TextChoices):
        LIBRARIAN = 'LIBRARIAN', _('Librarian')
        MEMBER = 'MEMBER', _('Member')

    user = models.OneToOneField(User, on_delete=models.CASCADE, null=True, blank=True, related_name='member_profile')
    member_id = models.CharField(max_length=50, unique=True, blank=True, null=True)
    name = models.CharField(max_length=255, blank=True, null=True)
    email = models.EmailField(max_length=255, blank=True, null=True)
    phone_number = models.CharField(max_length=20, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    membership_date = models.DateField(default=date.today, blank=True, null=True)
    role = models.CharField(max_length=20, choices=UserRole.choices, default=UserRole.MEMBER, verbose_name=_('Role'))

    def save(self, *args, **kwargs):
        is_new = self.pk is None
        # First save to ensure we have a primary key (pk) assigned.
        super().save(*args, **kwargs)

        if not self.member_id:

            pk_str = str(self.pk).zfill(2)
            self.member_id = f"MEM{pk_str}01"
            super().save(update_fields=['member_id'])

    def __str__(self):
        return self.name or f"Member {self.pk}"

    def is_librarian(self):
        """Check if user has librarian role"""
        return self.role == self.UserRole.LIBRARIAN

    def is_member(self):
        """Check if user has member role"""
        return self.role == self.UserRole.MEMBER
