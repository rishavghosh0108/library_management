from decimal import Decimal
from datetime import date
import threading

from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F, Expression
from django.utils import timezone
from django.core.validators import MinLengthValidator, MaxValueValidator, MinValueValidator

from config.models import BaseModel
from members.models import Member

_thread_locals = threading.local()


def _get_request():
    return getattr(_thread_locals, 'request', None)


class Category(BaseModel):

    class Meta:
        ordering = ["name"]
        verbose_name = "Category"
        verbose_name_plural = "Categories"

    name = models.CharField(unique=True ,max_length=255, validators=[MinLengthValidator(3)])
    description = models.TextField(blank=True)

    def clean(self, *args, **kwargs):
        super().clean()
        request = getattr(_thread_locals, "request", None)
        if request is not None and getattr(request, "POST", None) is not None:
            pass

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        self.clean()
        return self

    def __str__(self) -> str:
        return str(self.name)


class Author(BaseModel):

    class Meta:
        ordering = ["name"]
        verbose_name = "Author"
        verbose_name_plural = "Authors"

    name = models.CharField(max_length=100, validators=[MinLengthValidator(3)])
    biography = models.TextField(blank=True)
    birth_date = models.DateField(null=True, blank=True)

    def clean(self, *args, **kwargs):
        super().clean()
        request = getattr(_thread_locals, "request", None)
        if request is not None and getattr(request, "POST", None) is not None:
            pass

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        self.clean()
        return self

    def __str__(self) -> str:
        return str(self.name)


class Book(BaseModel):

    class Meta:
        ordering = ["title"]
        verbose_name = "Book"
        verbose_name_plural = "Books"

    title = models.CharField(max_length=255)
    isbn = models.CharField(max_length=13, unique=True)
    authors = models.ManyToManyField(Author, related_name="books")
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name="books")
    publication_year = models.PositiveIntegerField(validators=[MinValueValidator(1450), MaxValueValidator(date.today().year)])
    total_copies = models.PositiveIntegerField(default=1)
    available_copies = models.PositiveIntegerField(default=1)
    status = models.BooleanField(default=True)

    def clean(self, *args, **kwargs):
        super().clean()

        if self.isbn and self.__class__.objects.filter(isbn=self.isbn).exclude(pk=self.pk).exists():
            raise ValidationError({"isbn": "ISBN must be unique."})

        if self.available_copies > self.total_copies:
            raise ValidationError({"available_copies": "Available copies cannot exceed total copies."})

        if self.available_copies < 0:
            raise ValidationError({"available_copies": "Available copies cannot be negative."})

    def save(self, *args, **kwargs):
        is_expression = isinstance(self.available_copies, Expression)
        previous_total_copies = None
        previous_available_copies = None

        if self.pk:
            previous = Book.objects.filter(pk=self.pk).only('total_copies', 'available_copies').first()
            if previous is not None:
                previous_total_copies = previous.total_copies
                previous_available_copies = previous.available_copies

        if not is_expression:
            if self.available_copies > self.total_copies:
                self.available_copies = self.total_copies
            if self.available_copies < 0:
                self.available_copies = 0

            if previous_total_copies is not None and previous_total_copies != self.total_copies:
                # Adjust available_copies predictably when total_copies changes.
                # If total increased and available was not explicitly changed (i.e. still equals
                # the previous available), grow available by the same delta. If available was
                # explicitly changed by the caller, respect that value but clamp it to valid
                # bounds. In all cases ensure 0 <= available_copies <= total_copies.
                delta = self.total_copies - previous_total_copies
                if previous_available_copies is None:
                    # No previous value available from DB; clamp current value.
                    self.available_copies = min(self.total_copies, max(0, self.available_copies))
                else:
                    if delta > 0:
                        # Total increased
                        if self.available_copies == previous_available_copies:
                            # Implicit update: increase available by same delta
                            self.available_copies = min(self.total_copies, previous_available_copies + delta)
                        else:
                            # Explicit available provided: clamp to bounds
                            self.available_copies = min(self.total_copies, max(0, self.available_copies))
                    else:
                        # Total decreased or unchanged: ensure available does not exceed new total
                        self.available_copies = min(self.total_copies, max(0, self.available_copies))

            self.status = self.available_copies > 0

        super().save(*args, **kwargs)

        if is_expression:
            try:
                self.refresh_from_db(fields=["available_copies"])
                self.status = self.available_copies > 0
                Book.objects.filter(pk=self.pk).update(status=self.status)
            except Exception:
                pass
        else:
            self.clean()
            self.refresh_from_db(fields=["available_copies", "status"])
            if self.status != (self.available_copies > 0):
                Book.objects.filter(pk=self.pk).update(status=self.available_copies > 0)
        return self

    def __str__(self) -> str:
        return str(self.title)


class BorrowRecord(BaseModel):

    class BorrowStatus(models.TextChoices):
        BORROWED = "BORROWED", "Borrowed"
        RETURNED = "RETURNED", "Returned"
        OVERDUE = "OVERDUE", "Overdue"

    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name="borrow_records")
    member = models.ForeignKey(Member, on_delete=models.CASCADE, related_name="borrow_records")
    issue_date = models.DateField()
    due_date = models.DateField()
    return_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=10, choices=BorrowStatus.choices, default=BorrowStatus.BORROWED)
    fine_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))

    MAX_BORROW_PER_MEMBER = 5
    DAILY_FINE_RATE = Decimal('10.00')

    def clean(self, *args, **kwargs):
        super().clean()

        if self.due_date < self.issue_date:
            raise ValidationError("Due date must be after issue date.")

        if self.issue_date > date.today():
            raise ValidationError("Issue date cannot be in the future.")

        if self.book and self.pk is None and self.book.available_copies <= 0:
            raise ValidationError("Cannot issue a book with no available copies.")

        borrowed_count = BorrowRecord.objects.filter(
            member=self.member,
            status__in=[self.BorrowStatus.BORROWED, self.BorrowStatus.OVERDUE],
        ).exclude(pk=self.pk).count()
        if borrowed_count >= self.MAX_BORROW_PER_MEMBER and self.status == self.BorrowStatus.BORROWED:
            raise ValidationError(f"A member may borrow at most {self.MAX_BORROW_PER_MEMBER} books.")

    @property
    def days_overdue(self):
        if self.return_date:
            reference = self.return_date
        else:
            reference = timezone.localdate()

        if reference <= self.due_date:
            return 0

        return (reference - self.due_date).days

    def calculate_fine(self):
        if self.days_overdue <= 0:
            return Decimal('0.00')
        return self.DAILY_FINE_RATE * Decimal(self.days_overdue)

    @property
    def unpaid_fine(self):
        return self.fines.filter(is_paid=False).first()

    def save(self, *args, **kwargs):
        is_new = self.pk is None
        old_record = None

        if not is_new:
            old_record = BorrowRecord.objects.filter(pk=self.pk).first()

        if self.return_date:
            # Only calculate fine when book is actually returned
            self.fine_amount = self.calculate_fine()
            if self.status != self.BorrowStatus.RETURNED:
                self.status = self.BorrowStatus.RETURNED
        elif self.due_date < timezone.localdate():
            # Mark as overdue but don't calculate fine until returned
            self.status = self.BorrowStatus.OVERDUE
            # Don't set fine_amount here - it should only be calculated on return
        else:
            self.status = self.BorrowStatus.BORROWED
            self.fine_amount = Decimal('0.00')

        if is_new:
            if self.book.available_copies <= 0:
                raise ValueError("Cannot issue a book with no available copies.")
            self.full_clean()
            self.book.refresh_from_db(fields=['available_copies', 'total_copies'])
            self.book.available_copies = F('available_copies') - 1
            self.book.save(update_fields=['available_copies'])
        elif old_record and old_record.status != self.status:
            if old_record.status != self.BorrowStatus.RETURNED and self.status == self.BorrowStatus.RETURNED:
                self.book.refresh_from_db(fields=['available_copies', 'total_copies'])
                self.book.available_copies = F('available_copies') + 1
                self.book.save(update_fields=['available_copies'])

        super().save(*args, **kwargs)
        self.refresh_from_db()

        if self.fine_amount > Decimal('0.00'):
            fine, created = Fine.objects.get_or_create(
                borrow_record=self,
                defaults={
                    'amount': self.fine_amount,
                    'days_overdue': self.days_overdue,
                    'is_paid': False,
                },
            )
            if not created:
                if fine.amount != self.fine_amount or fine.days_overdue != self.days_overdue:
                    fine.amount = self.fine_amount
                    fine.days_overdue = self.days_overdue
                    fine.save(update_fields=['amount', 'days_overdue'])
        else:
            Fine.objects.filter(borrow_record=self, is_paid=False).delete()

        return self

    def __str__(self) -> str:
        return f"{self.book.title} borrowed by {self.member.user.username if self.member.user else self.member.name}"


class Fine(BaseModel):

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Fine"
        verbose_name_plural = "Fines"

    borrow_record = models.ForeignKey(BorrowRecord, on_delete=models.CASCADE, related_name="fines")
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    days_overdue = models.PositiveIntegerField()
    is_paid = models.BooleanField(default=False)
    
    def clean(self, *args, **kwargs):
        super().clean()
        request = getattr(_thread_locals, "request", None)
        if request is not None and getattr(request, "POST", None) is not None:
            pass

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        self.clean()
        return self

    def __str__(self) -> str:
        return f"Fine for {self.borrow_record.book.title} - {self.amount} (Paid: {self.is_paid})"