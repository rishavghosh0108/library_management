from datetime import timedelta

from django import forms
from django.db.models import Q
from django.utils import timezone

from members.models import Member
from .models import Author, Book, Category, BorrowRecord


class BookForm(forms.ModelForm):
    authors = forms.ModelMultipleChoiceField(
        queryset=Author.objects.order_by('name'),
        widget=forms.SelectMultiple(attrs={"class": "form-select"}),
        required=False,
    )
    category = forms.ModelChoiceField(
        queryset=Category.objects.order_by('name'),
        empty_label="Select a category",
        widget=forms.Select(attrs={"class": "form-select"}),
    )

    class Meta:
        model = Book
        fields = [
            "title",
            "isbn",
            "authors",
            "category",
            "publication_year",
            "total_copies",
            "available_copies",
            "status",
        ]
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control", "placeholder": "Book title"}),
            "isbn": forms.TextInput(attrs={"class": "form-control", "placeholder": "ISBN"}),
            "publication_year": forms.NumberInput(attrs={"class": "form-control", "placeholder": "Publication year"}),
            "total_copies": forms.NumberInput(attrs={"class": "form-control", "min": 1}),
            "available_copies": forms.NumberInput(attrs={"class": "form-control", "min": 0}),
            "status": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }
        labels = {
            "status": "Available for lending",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        category_field = self.fields.get('category')
        if category_field is not None:
            choices = list(category_field.choices)
            category_field.choices = [('', 'Select a category'), ('new-category', '+ Create category')] + [choice for choice in choices if choice[0] != '']
        # Adjust authors field presentation
        authors_field = self.fields.get('authors')
        if authors_field is not None:
            # nothing special to do here; leave the multiple select as-is
            pass


class AuthorForm(forms.ModelForm):
    class Meta:
        model = Author
        fields = ["name", "biography", "birth_date"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control", "placeholder": "Author name"}),
            "biography": forms.Textarea(attrs={"class": "form-control", "rows": 3, "placeholder": "Biography"}),
            "birth_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
        }
        labels = {
            "name": "Author name",
            "biography": "Biography",
            "birth_date": "Birth date",
        }

    def clean_name(self):
        name = self.cleaned_data.get("name")
        if name is not None:
            name = name.strip()
            if len(name) < 3:
                raise forms.ValidationError("Name must be at least 3 characters long.")
        return name


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ["name", "description"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control", "placeholder": "Category name"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 3, "placeholder": "Description (optional)"}),
        }
        labels = {
            "name": "Category name",
            "description": "Description",
        }


class BorrowRecordForm(forms.ModelForm):
    member = forms.ModelChoiceField(
        queryset=Member.objects.filter(role='MEMBER').order_by('name'),
        widget=forms.Select(attrs={"class": "form-select"}),
        empty_label="Select a member",
    )

    class Meta:
        model = BorrowRecord
        fields = ["member", "issue_date", "due_date"]
        widgets = {
            "issue_date": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
            "due_date": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
        }
        labels = {
            "member": "Member",
            "issue_date": "Issue date",
            "due_date": "Due date",
        }

    def __init__(self, *args, book=None, **kwargs):
        super().__init__(*args, **kwargs)
        if book:
            self.instance.book = book
        if not self.initial.get('issue_date'):
            self.initial['issue_date'] = timezone.localdate()
        if not self.initial.get('due_date'):
            self.initial['due_date'] = timezone.localdate() + timedelta(days=14)

    def clean(self):
        cleaned_data = super().clean()
        issue_date = cleaned_data.get('issue_date')
        due_date = cleaned_data.get('due_date')
        member = cleaned_data.get('member')
        today = timezone.localdate()
        tomorrow = today + timedelta(days=1)

        # Validate issue_date
        if issue_date is not None:
            if issue_date > today:
                self.add_error('issue_date', 'Issue date cannot be in the future. Select today or an earlier date.')

        # Validate due_date
        if due_date is not None:
            if due_date < tomorrow:
                self.add_error('due_date', 'Due date must be tomorrow or later.')

        # Validate relationship between dates
        if issue_date is not None and due_date is not None:
            if due_date <= issue_date:
                self.add_error('due_date', 'Due date must be after the issue date.')

        # Check if member already has an active borrow for the same book
        if member is not None and self.instance.book is not None:
            existing_borrow = BorrowRecord.objects.filter(
                member=member,
                book=self.instance.book,
                status__in=[BorrowRecord.BorrowStatus.BORROWED, BorrowRecord.BorrowStatus.OVERDUE]
            ).exclude(pk=self.instance.pk).exists()
            
            if existing_borrow:
                self.add_error(None, f'This member already has an active borrow of "{self.instance.book.title}". They must return it before borrowing again.')

        return cleaned_data


class BookReturnForm(forms.ModelForm):
    class Meta:
        model = BorrowRecord
        fields = ["return_date"]
        widgets = {
            "return_date": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
        }
        labels = {
            "return_date": "Return Date",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.initial.get('return_date'):
            self.initial['return_date'] = timezone.localdate()
