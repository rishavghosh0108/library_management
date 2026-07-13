from django.contrib.auth import authenticate, login, logout
from django.core.cache import cache
from django.db.models import Count, Sum
from django.http import JsonResponse, HttpResponseNotAllowed
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from datetime import date

from books.models import Book, BorrowRecord, Fine
from members.models import Member
from .models import Notification

from base.decorators import login_required
from django.contrib.auth.models import User


# Create your views here.

def login_user(request):
    if request.user.is_authenticated:
        return redirect('dashboard-page')

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')

        errors = {}
        form_data = {
            'username': username,
        }

        if not username:
            errors['username'] = 'Username is required.'
        if not password:
            errors['password'] = 'Password is required.'

        if not errors:
            from django.contrib.auth import authenticate, login

            user = authenticate(request, username=username, password=password)
            if user is not None:
                login(request, user)
                return redirect('dashboard-page')
            errors['password'] = 'Invalid username or password.'

        return render(request, 'login.html', {
            'errors': errors,
            'form_data': form_data,
        })

    return render(request, 'login.html', {'form_data': {}})


def register_user(request):
    if request.user.is_authenticated:
        return redirect('dashboard-page')

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        email = request.POST.get('email', '').strip()
        phone_number = request.POST.get('phone_number', '').strip()
        address = request.POST.get('address', '').strip()
        password1 = request.POST.get('password1', '')
        password2 = request.POST.get('password2', '')
        selected_role = request.POST.get('role', Member.UserRole.MEMBER)

        errors = {}
        form_data = {
            'username': username,
            'first_name': first_name,
            'last_name': last_name,
            'email': email,
            'phone_number': phone_number,
            'address': address,
            'role': selected_role,
        }

        if not username:
            errors['username'] = 'Username is required.'
        if not first_name:
            errors['first_name'] = 'First name is required.'
        if not last_name:
            errors['last_name'] = 'Last name is required.'
        if not email:
            errors['email'] = 'Email is required.'
        if not phone_number:
            errors['phone_number'] = 'Mobile number is required.'
        if not address:
            errors['address'] = 'Address is required.'
        if not password1:
            errors['password1'] = 'Password is required.'
        if not password2:
            errors['password2'] = 'Please confirm your password.'
        if password1 and password2 and password1 != password2:
            errors['password2'] = 'Passwords do not match.'

        if username and User.objects.filter(username=username).exists():
            errors['username'] = 'Username already exists.'
        if email and User.objects.filter(email=email).exists():
            errors['email'] = 'Email already exists.'

        if selected_role not in [Member.UserRole.LIBRARIAN, Member.UserRole.MEMBER]:
            selected_role = Member.UserRole.MEMBER
            form_data['role'] = selected_role

        if errors:
            return render(request, 'signup.html', {
                'errors': errors,
                'form_data': form_data,
            })

        is_staff = selected_role == Member.UserRole.LIBRARIAN
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password1,
            first_name=first_name,
            last_name=last_name,
            is_staff=is_staff,
        )
        login(request, user)
        Member.objects.create(
            user=user,
            name=f"{first_name} {last_name}".strip(),
            email=email,
            phone_number=phone_number,
            address=address,
            membership_date=date.today(),
            role=selected_role,
        )

        return redirect('dashboard-page')

    return render(request, 'signup.html', {'form_data': {}})

@login_required
def logout_user(request):
    logout(request)
    return redirect('login')


def _get_monthly_issue_data(months=6, member=None):
    today = timezone.localdate()
    labels = []
    data = []

    for offset in range(months - 1, -1, -1):
        month_number = today.month - offset
        year = today.year + (month_number - 1) // 12
        month = ((month_number - 1) % 12) + 1
        start_date = date(year, month, 1)

        if month == 12:
            next_year, next_month = year + 1, 1
        else:
            next_year, next_month = year, month + 1

        end_date = date(next_year, next_month, 1)
        
        if member:
            count = BorrowRecord.objects.filter(
                member=member,
                issue_date__gte=start_date,
                issue_date__lt=end_date
            ).count()
        else:
            count = BorrowRecord.objects.filter(issue_date__gte=start_date, issue_date__lt=end_date).count()

        labels.append(start_date.strftime('%b'))
        data.append(count)

    return {
        'labels': labels,
        'data': data,
    }


def _get_dashboard_metrics(member=None):
    from decimal import Decimal

    cache_key = f"dashboard_metrics:{'member' if member else 'librarian'}"
    cached_metrics = cache.get(cache_key)
    if cached_metrics is not None:
        return cached_metrics
    
    if member:
        # For member dashboard - show only their data
        total_books = Book.objects.count()
        total_members = 1
        
        active_borrow_records = BorrowRecord.objects.filter(
            member=member,
            status__in=[BorrowRecord.BorrowStatus.BORROWED, BorrowRecord.BorrowStatus.OVERDUE]
        )
        books_issued = active_borrow_records.count()
        books_available = Book.objects.filter(available_copies__gt=0).count()
        overdue_books = BorrowRecord.objects.filter(
            member=member,
            status=BorrowRecord.BorrowStatus.OVERDUE
        ).count()
        
        # Calculate total fine for this member
        returned_fine = Decimal('0.00')
        returned_records = BorrowRecord.objects.filter(
            member=member,
            status=BorrowRecord.BorrowStatus.RETURNED
        )
        for record in returned_records:
            returned_fine += record.calculate_fine()
        
        # Add pending fines from overdue books not yet returned
        pending_fines = Decimal('0.00')
        overdue_not_returned = BorrowRecord.objects.filter(
            member=member,
            status=BorrowRecord.BorrowStatus.OVERDUE,
            return_date__isnull=True
        )
        for record in overdue_not_returned:
            pending_fines += record.DAILY_FINE_RATE * Decimal(record.days_overdue)
        
        # Fine collected = paid fines from Fine table for this member
        fine_collected = Fine.objects.filter(
            borrow_record__member=member,
            is_paid=True
        ).aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
        
        # Total fine = returned book fines + pending overdue fines
        total_fine = returned_fine + pending_fines
    else:
        # For librarian dashboard - show all data
        total_books = Book.objects.count()
        total_members = Member.objects.count()

        active_borrow_records = BorrowRecord.objects.filter(
            status__in=[BorrowRecord.BorrowStatus.BORROWED, BorrowRecord.BorrowStatus.OVERDUE]
        )
        books_issued = active_borrow_records.count()
        # Count unique books with available copies in stock
        books_available = Book.objects.filter(available_copies__gt=0).count()
        overdue_books = BorrowRecord.objects.filter(status=BorrowRecord.BorrowStatus.OVERDUE).count()
        
        # Calculate total fine: 
        # 1. Fines from returned books (whether paid or unpaid)
        # 2. Plus pending fines from overdue books not yet returned
        
        returned_fine = Decimal('0.00')
        returned_records = BorrowRecord.objects.filter(status=BorrowRecord.BorrowStatus.RETURNED)
        for record in returned_records:
            returned_fine += record.calculate_fine()
        
        # Add pending fines from overdue books not yet returned
        pending_fines = Decimal('0.00')
        overdue_not_returned = BorrowRecord.objects.filter(
            status=BorrowRecord.BorrowStatus.OVERDUE,
            return_date__isnull=True
        )
        for record in overdue_not_returned:
            pending_fines += record.DAILY_FINE_RATE * Decimal(record.days_overdue)
        
        # Fine collected = paid fines from Fine table
        fine_collected = Fine.objects.filter(is_paid=True).aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
        
        # Total fine = returned book fines + pending overdue fines
        total_fine = returned_fine + pending_fines

    metrics = {
        'total_books': total_books,
        'total_members': total_members,
        'books_issued': books_issued,
        'books_available': books_available,
        'overdue_books': overdue_books,
        'fine_collected': float(fine_collected),
        'total_fine': float(total_fine),
    }

    cache.set(cache_key, metrics, 300)
    for metric_name, metric_value in metrics.items():
        cache.set(f"{cache_key}:{metric_name}", metric_value, 300)

    return metrics

@login_required
def home(request):
    # Get member profile
    member = getattr(request.user, 'member_profile', None)
    
    if request.user.is_staff:
        # Librarian view - show all data
        metrics = _get_dashboard_metrics()
        monthly_issue_data = _get_monthly_issue_data()
        recent_records = (
            BorrowRecord.objects.select_related('book', 'member')
            .order_by('-updated_at')[:6]
        )
    else:
        # Member view - show only their data
        metrics = _get_dashboard_metrics(member=member)
        monthly_issue_data = _get_monthly_issue_data(member=member)
        recent_records = (
            BorrowRecord.objects.filter(member=member)
            .select_related('book', 'member')
            .order_by('-updated_at')[:6]
        )
    
    top_books = (
        Book.objects.annotate(borrow_count=Count('borrow_records'))
        .order_by('-borrow_count', '-created_at')[:10]
        .prefetch_related('authors')
    )
    for book in top_books:
        authors = list(book.authors.all())
        book.author = authors[0].name if authors else None

    recent_activities = []
    for record in recent_records:
        action = 'Returned' if record.status == BorrowRecord.BorrowStatus.RETURNED else 'Issued'
        if record.status == BorrowRecord.BorrowStatus.OVERDUE:
            action = 'Overdue'
        recent_activities.append({
            'member': record.member.name or record.member.member_id,
            'message': f"{action} '{record.book.title}' on {record.issue_date.strftime('%Y-%m-%d')}"
        })

    return render(request, 'dashboard.html', {
        'total_books': metrics['total_books'],
        'total_members': metrics['total_members'],
        'books_issued': metrics['books_issued'],
        'books_available': metrics['books_available'],
        'overdue_books': metrics['overdue_books'],
        'total_fine': metrics['total_fine'],
        'monthly_issue_data': monthly_issue_data,
        'top_books': top_books,
        'recent_activities': recent_activities,
        'has_books_app': True,
        'has_members_app': True,
    })

@login_required
def dashboard_metrics_api(request):
    return JsonResponse(_get_dashboard_metrics())

@login_required
def total_books_api(request):
    return JsonResponse({'total_books': _get_dashboard_metrics()['total_books']})

@login_required
def total_members_api(request):
    return JsonResponse({'total_members': _get_dashboard_metrics()['total_members']})

@login_required
def books_issued_api(request):
    return JsonResponse({'books_issued': _get_dashboard_metrics()['books_issued']})

@login_required
def overdue_books_api(request):
    return JsonResponse({'overdue_books': _get_dashboard_metrics()['overdue_books']})

@login_required
def books_available_api(request):
    return JsonResponse({'books_available': _get_dashboard_metrics()['books_available']})

@login_required
def fine_collected_api(request):
    return JsonResponse({'fine_collected': _get_dashboard_metrics()['fine_collected']})

@login_required
def books_by_category_api(request):
    """API endpoint to get books by category with top 10 and Other grouping"""
    from django.db.models import Count
    from books.models import Category
    
    # Get all categories with book count
    categories = (
        Category.objects.annotate(book_count=Count('books'))
        .filter(book_count__gt=0)
        .order_by('-book_count')
    )
    
    categories_list = list(categories)
    
    if len(categories_list) <= 10:
        # If 10 or fewer categories, return all
        data = {
            'labels': [cat.name for cat in categories_list],
            'data': [cat.book_count for cat in categories_list],
            'categories': [cat.name for cat in categories_list],
        }
    else:
        # Get top 10 and group the rest as "Other"
        top_10 = categories_list[:10]
        others = categories_list[10:]
        
        other_count = sum(cat.book_count for cat in others)
        other_names = [cat.name for cat in others]
        
        labels = [cat.name for cat in top_10] + ['Other']
        data_values = [cat.book_count for cat in top_10] + [other_count]
        category_names = [cat.name for cat in top_10] + [', '.join(other_names)]
        
        data = {
            'labels': labels,
            'data': data_values,
            'categories': category_names,
        }
    
    return JsonResponse(data)


@login_required
def notification_list(request):
    if request.user.is_staff:
        notifications = Notification.objects.order_by('-created_at')
    else:
        profile = getattr(request.user, 'member_profile', None)
        notifications = profile.notifications.order_by('-created_at') if profile is not None else Notification.objects.none()
    return render(request, 'notifications.html', {'notifications': notifications})


@login_required
def mark_notification_read(request, pk):
    notification = get_object_or_404(Notification, pk=pk)
    profile = getattr(request.user, 'member_profile', None)
    if not request.user.is_staff and notification.recipient != profile:
        return redirect('notifications-list')
    notification.status = Notification.NotificationStatus.READ
    notification.save(update_fields=['status'])
    return redirect('notifications-list')


@login_required
def reports_page(request):
    metrics = _get_dashboard_metrics()
    top_books = (
        Book.objects.annotate(borrow_count=Count('borrow_records'))
        .order_by('-borrow_count', '-created_at')[:10]
        .prefetch_related('authors')
    )
    overdue_records = (
        BorrowRecord.objects.filter(status=BorrowRecord.BorrowStatus.OVERDUE)
        .select_related('book', 'member')
        .order_by('-due_date')[:20]
    )
    return render(request, 'reports.html', {
        'metrics': metrics,
        'top_books': top_books,
        'overdue_records': overdue_records,
    })

@login_required
def notifications_api(request):
    if request.method == 'GET':
        notifications = Notification.objects.order_by('-created_at')
        payload = [
            {
                'id': n.pk,
                'recipient': n.recipient.member_id if n.recipient else None,
                'message': n.message,
                'status': n.status,
                'created_at': n.created_at.isoformat() if n.created_at else None,
            }
            for n in notifications
        ]
        return JsonResponse({'notifications': payload})
    return HttpResponseNotAllowed(['GET'])

