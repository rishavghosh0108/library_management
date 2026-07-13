import json
from datetime import timedelta

from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import HttpResponseNotAllowed, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from base.decorators import librarian_required, login_required, member_required
from members.models import Member
from .forms import AuthorForm, BookForm, CategoryForm, BorrowRecordForm, BookReturnForm
from .models import Author, Book, Category, BorrowRecord, Fine

# Book views


def _serialize_book(book):
    return {
        'id': book.pk,
        'title': book.title,
        'isbn': book.isbn,
        'authors': [a.name for a in book.authors.all()],
        'category': book.category.name if book.category else None,
        'publication_year': book.publication_year,
        'total_copies': book.total_copies,
        'available_copies': book.available_copies,
        'status': book.status,
        'created_at': book.created_at.isoformat() if book.created_at else None,
        'updated_at': book.updated_at.isoformat() if book.updated_at else None,
    }


def _serialize_borrow_record(record):
    # Calculate the fine to display: for overdue books not yet returned,
    # show the calculated fine; otherwise show the stored fine_amount
    fine_to_display = record.fine_amount
    
    if record.status == BorrowRecord.BorrowStatus.OVERDUE and not record.return_date:
        # Calculate pending fine for overdue books not yet returned
        fine_to_display = record.calculate_fine()
    
    return {
        'id': record.pk,
        'book': {
            'id': record.book.pk,
            'title': record.book.title,
        },
        'member': {
            'id': record.member.pk,
            'name': record.member.name,
            'member_id': record.member.member_id,
        },
        'issue_date': record.issue_date.isoformat(),
        'due_date': record.due_date.isoformat(),
        'return_date': record.return_date.isoformat() if record.return_date else None,
        'status': record.status,
        'fine_amount': float(fine_to_display),
        'days_overdue': record.days_overdue,
        'created_at': record.created_at.isoformat() if record.created_at else None,
        'updated_at': record.updated_at.isoformat() if record.updated_at else None,
    }


@login_required
def book_list(request):
    query = request.GET.get('q', '').strip()
    category_id = request.GET.get('category', '').strip()
    status_filter = request.GET.get('status', '').strip()

    books = Book.objects.prefetch_related('authors', 'category').order_by('-created_at')
    if query:
        books = books.filter(
            Q(title__icontains=query)
            | Q(isbn__icontains=query)
            | Q(authors__name__icontains=query)
            | Q(category__name__icontains=query)
        )

    if category_id.isdigit():
        books = books.filter(category_id=category_id)

    if status_filter == 'available':
        books = books.filter(status=True)
    elif status_filter == 'unavailable':
        books = books.filter(status=False)

    categories = Category.objects.all()
    return render(
        request,
        'books/book_list.html',
        {
            'books': books,
            'query': query,
            'categories': categories,
            'selected_category': category_id,
            'status_filter': status_filter,
        },
    )

@login_required
@librarian_required
def book_add(request):
    # note: authors are a multiple select; provide link to add authors separately in the UI

    form = BookForm(request.POST or None)
    authors_exist = Author.objects.exists()
    if request.method == 'POST' and form.is_valid():
        form.save()
        return redirect('books-list')
    return render(
        request,
        'books/book_add.html',
        {
            'form': form,
            'authors_exist': authors_exist,
        },
    )

@login_required
@librarian_required
def book_edit(request, pk):
    book = get_object_or_404(Book, pk=pk)
    # authors handled via multiple select; creation of new authors is done separately

    form = BookForm(request.POST or None, instance=book)
    if request.method == 'POST' and form.is_valid():
        form.save()
        return redirect('books-list')
    return render(request, 'books/book_edit.html', {'form': form, 'book': book})

@login_required
@librarian_required
def book_delete(request, pk):
    book = get_object_or_404(Book, pk=pk)
    if request.method == 'POST':
        book.delete()
        return redirect('books-list')
    return render(request, 'books/book_delete.html', {'book': book})


@login_required
def book_detail(request, pk):
    book = get_object_or_404(Book, pk=pk)
    borrow_records = book.borrow_records.select_related('member').order_by('-issue_date')[:10]
    return render(request, 'books/book_detail.html', {
        'book': book,
        'borrow_records': borrow_records,
    })

@login_required
@librarian_required
def book_issue(request, pk):
    book = get_object_or_404(Book, pk=pk)
    if book.available_copies <= 0 or not book.status:
        return render(request, 'books/book_issue.html', {
            'book': book,
            'error': 'This book is currently unavailable for lending.',
        })

    form = BorrowRecordForm(request.POST or None, book=book)
    if request.method == 'POST' and form.is_valid():
        borrow_record = form.save(commit=False)
        borrow_record.full_clean()  # Validate the complete instance with book set
        borrow_record.save()
        return redirect('books-detail', pk=book.pk)

    return render(request, 'books/book_issue.html', {'book': book, 'form': form})

@login_required
@librarian_required
def book_return(request, pk):
    borrow_record = get_object_or_404(BorrowRecord, pk=pk)
    if borrow_record.status == BorrowRecord.BorrowStatus.RETURNED:
        return render(request, 'books/book_return.html', {
            'borrow_record': borrow_record,
            'error': 'This book has already been returned.',
        })

    form = BookReturnForm(request.POST or None, instance=borrow_record)
    if request.method == 'POST' and form.is_valid():
        return_date = form.cleaned_data.get('return_date')
        borrow_record.return_date = return_date or timezone.localdate()
        borrow_record.save()
        return redirect('books-detail', pk=borrow_record.book.pk)

    return render(request, 'books/book_return.html', {'borrow_record': borrow_record, 'form': form})

@login_required
@librarian_required
def pay_fine(request, fine_pk):
    fine = get_object_or_404(Fine, pk=fine_pk)
    if request.method == 'POST':
        fine.is_paid = True
        fine.save(update_fields=['is_paid'])
        return redirect('borrow-records-list')
    return render(request, 'books/fine_pay.html', {'fine': fine})

@login_required
@librarian_required
def borrow_record_list(request):
    status_filter = request.GET.get('status', '').strip().upper()
    query = request.GET.get('q', '').strip()
    borrow_records = BorrowRecord.objects.select_related('book', 'member').order_by('-issue_date')

    if status_filter in BorrowRecord.BorrowStatus.values:
        borrow_records = borrow_records.filter(status=status_filter)

    if query:
        borrow_records = borrow_records.filter(
            Q(book__title__icontains=query)
            | Q(member__name__icontains=query)
            | Q(member__member_id__icontains=query)
        )

    paginator = Paginator(borrow_records, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'books/borrow_record_list.html', {
        'borrow_records': page_obj,
        'status_filter': status_filter.lower(),
        'query': query,
        'page_obj': page_obj,
    })


@login_required
def category_list(request):
    query = request.GET.get('q', '').strip()
    categories = Category.objects.order_by('name')
    if query:
        categories = categories.filter(
            Q(name__icontains=query)
            | Q(description__icontains=query)
        )

    is_librarian = False
    if request.user.is_authenticated:
        if request.user.is_staff:
            is_librarian = True
        else:
            profile = getattr(request.user, 'member_profile', None)
            if profile is not None:
                is_librarian = profile.is_librarian()

    return render(
        request,
        'books/category_list.html',
        {
            'categories': categories,
            'query': query,
            'is_librarian': is_librarian,
        },
    )

@login_required
@librarian_required
def category_add(request):
    form = CategoryForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        return redirect('categories-list')
    return render(request, 'books/category_add.html', {'form': form})

@login_required
@librarian_required
def category_edit(request, pk):
    category = get_object_or_404(Category, pk=pk)
    form = CategoryForm(request.POST or None, instance=category)
    if request.method == 'POST' and form.is_valid():
        form.save()
        return redirect('categories-list')
    return render(request, 'books/category_add.html', {'form': form, 'category': category})


@librarian_required
def category_delete(request, pk):
    category = get_object_or_404(Category, pk=pk)
    if request.method == 'POST':
        category.delete()
        return redirect('categories-list')
    return render(request, 'books/category_delete.html', {'category': category})


@login_required
def author_list(request):
    query = request.GET.get('q', '').strip()
    authors = Author.objects.order_by('name')
    if query:
        authors = authors.filter(
            Q(name__icontains=query)
            | Q(biography__icontains=query)
        )
    return render(request, 'books/author_list.html', {'authors': authors, 'query': query})


@login_required
def author_detail(request, pk):
    author = get_object_or_404(Author, pk=pk)
    # show recent books by this author to all users
    books = Book.objects.filter(authors=author).prefetch_related('authors', 'category').order_by('-created_at')
    return render(request, 'books/author_detail.html', {
        'author': author,
        'books': books,
    })

@login_required
@librarian_required
def author_add(request):
    form = AuthorForm(request.POST or None)
    if request.method == 'POST':
        if form.is_valid():
            form.save()
            return redirect('authors-list')
    return render(request, 'books/author_add.html', {'form': form})


@librarian_required
def author_edit(request, pk):
    author = get_object_or_404(Author, pk=pk)
    form = AuthorForm(request.POST or None, instance=author)
    if request.method == 'POST':
        if form.is_valid():
            form.save()
            return redirect('authors-list')
    return render(request, 'books/author_edit.html', {'form': form, 'author': author})

@login_required
@librarian_required
def author_delete(request, pk):
    author = get_object_or_404(Author, pk=pk)
    if request.method == 'POST':
        author.delete()
        return redirect('authors-list')
    return render(request, 'books/author_delete.html', {'author': author})


@login_required
def books_api(request):
    if request.method == 'GET':
        books = Book.objects.prefetch_related('authors', 'category').order_by('-created_at')
        return JsonResponse({'books': [_serialize_book(book) for book in books]})

    if request.method == 'POST':
        try:
            payload = json.loads(request.body.decode('utf-8'))
        except (ValueError, TypeError):
            payload = request.POST

        form = BookForm(payload)
        if form.is_valid():
            book = form.save()
            return JsonResponse(_serialize_book(book), status=201)

        return JsonResponse({'errors': form.errors}, status=400)

    return HttpResponseNotAllowed(['GET', 'POST'])


@login_required
def book_detail_api(request, pk):
    book = get_object_or_404(Book, pk=pk)

    if request.method == 'GET':
        return JsonResponse(_serialize_book(book))

    if request.method in ['PUT', 'PATCH']:
        try:
            payload = json.loads(request.body.decode('utf-8'))
        except (ValueError, TypeError):
            return JsonResponse({'error': 'Invalid JSON body'}, status=400)

        form = BookForm(payload, instance=book)
        if form.is_valid():
            book = form.save()
            return JsonResponse(_serialize_book(book))

        return JsonResponse({'errors': form.errors}, status=400)

    if request.method == 'DELETE':
        book.delete()
        return JsonResponse({'deleted': True})

    return HttpResponseNotAllowed(['GET', 'PUT', 'PATCH', 'DELETE'])


@login_required
def borrow_records_api(request):
    if request.method == 'GET':
        records = BorrowRecord.objects.select_related('book', 'member').order_by('-issue_date')
        return JsonResponse({'borrow_records': [_serialize_borrow_record(record) for record in records]})

    return HttpResponseNotAllowed(['GET'])


@login_required
def borrow_record_detail_api(request, pk):
    record = get_object_or_404(BorrowRecord, pk=pk)
    if request.method == 'GET':
        return JsonResponse(_serialize_borrow_record(record))

    return HttpResponseNotAllowed(['GET'])
