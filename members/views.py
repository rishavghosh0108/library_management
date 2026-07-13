import json

from django.contrib.auth.models import User
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.http import JsonResponse, HttpResponseNotAllowed
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.crypto import get_random_string

from base.decorators import librarian_required, login_required
from .forms import MemberForm
from .models import Member

@login_required
@librarian_required
def member_list(request):
    query = request.GET.get('q', '').strip()
    role_filter = request.GET.get('role', '').strip()
    from django.db.models import Count
    members = Member.objects.annotate(
        active_borrows=Count('borrow_records', filter=Q(borrow_records__status__in=['BORROWED', 'OVERDUE']))
    ).order_by('-created_at')
    if query:
        members = members.filter(
            Q(name__icontains=query)
            | Q(email__icontains=query)
            | Q(member_id__icontains=query)
            | Q(phone_number__icontains=query)
        )
    if role_filter:
        # Accept both display names and raw values; normalize to raw value if possible
        if role_filter.upper() in [r[0] for r in Member.UserRole.choices]:
            members = members.filter(role=role_filter.upper())

    return render(request, 'members/member_list.html', {'members': members, 'query': query, 'role_filter': role_filter})


@login_required
@librarian_required
def member_add(request):
    form = MemberForm(request.POST or None, current_user=request.user)
    if request.method == 'POST' and form.is_valid():
        cleaned = form.cleaned_data
        name = cleaned.get('name') or ''
        email = cleaned.get('email') or ''
        phone_number = cleaned.get('phone_number') or ''
        address = cleaned.get('address') or ''
        membership_date = cleaned.get('membership_date')
        role = cleaned.get('role')

        member = Member(
            name=name,
            email=email,
            phone_number=phone_number,
            address=address,
            membership_date=membership_date,
            role=role,
        )

        username = (name or email or 'member').lower().replace(' ', '')
        username = ''.join(ch for ch in username if ch.isalnum() or ch in '._-') or 'member'
        if len(username) > 30:
            username = username[:30]

        random_password = form.cleaned_data.get('password') or get_random_string(12)

        try:
            if email:
                user = User.objects.filter(email__iexact=email).first()
                if user is not None:
                    if not user.email:
                        user.email = email
                        user.save()
                else:
                    try:
                        user = User.objects.create_user(username=username, email=email, password=random_password)
                        user.first_name = name
                        user.save()
                    except IntegrityError:
                        for _ in range(3):
                            alt_username = f"{username}_{get_random_string(4)}"
                            try:
                                user = User.objects.create_user(username=alt_username, email=email, password=random_password)
                                user.first_name = name
                                user.save()
                                break
                            except IntegrityError:
                                user = None
                        if not user:
                            form.add_error(None, 'Unable to create user due to a concurrent update. Please try again.')
                            return render(request, 'members/member_add.html', {'form': form})
            else:
                try:
                    user = User.objects.create_user(username=username, email='', password=random_password)
                    user.first_name = name
                    user.save()
                except IntegrityError:
                    for _ in range(3):
                        alt_username = f"{username}_{get_random_string(4)}"
                        try:
                            user = User.objects.create_user(username=alt_username, email='', password=random_password)
                            user.first_name = name
                            user.save()
                            break
                        except IntegrityError:
                            user = None
                    if not user:
                        form.add_error(None, 'Unable to create user due to a concurrent update. Please try again.')
                        return render(request, 'members/member_add.html', {'form': form})

            member.user = user
            member.save()
        except IntegrityError:
            form.add_error(None, 'Unable to create member due to a concurrent update. Please try again.')
            return render(request, 'members/member_add.html', {'form': form})

        return redirect('members-list')

    return render(request, 'members/member_add.html', {'form': form})


@login_required
@librarian_required
def member_edit(request, pk):
    member = get_object_or_404(Member, pk=pk)
    form = MemberForm(request.POST or None, instance=member, current_user=request.user)
    if request.method == 'POST' and form.is_valid():
        form.save()
        return redirect('members-list')

    return render(request, 'members/member_edit.html', {'form': form, 'member': member})

@login_required
@librarian_required
def member_delete(request, pk):
    member = get_object_or_404(Member, pk=pk)
    if request.method == 'POST':
        member.delete()
        return redirect('members-list')

    return render(request, 'members/member_delete.html', {'member': member})

@login_required
def member_detail(request, pk):
    member = get_object_or_404(Member, pk=pk)
    # Only librarians or the member themself may view full member details.
    if not request.user.is_staff:
        profile = getattr(request.user, 'member_profile', None)
        if profile is None or profile.pk != member.pk:
            return redirect('members-list')

    borrow_records = member.borrow_records.select_related('book').order_by('-issue_date')[:10]
    return render(request, 'members/member_detail.html', {
        'member': member,
        'borrow_records': borrow_records,
    })

@login_required
def members_api(request):
    # Deprecated: use DRF endpoints at `/api/members/` instead.
    return HttpResponseNotAllowed(['GET'])

@login_required
def member_detail_api(request, pk):
    member = get_object_or_404(Member, pk=pk)
    if request.method == 'GET':
        # Only librarians or the member themself may retrieve full API details.
        if not request.user.is_staff:
            profile = getattr(request.user, 'member_profile', None)
            if profile is None or profile.pk != member.pk:
                return JsonResponse({'detail': 'Forbidden'}, status=403)

        borrow_history = [
            {
                'id': record.pk,
                'book_title': record.book.title,
                'issue_date': record.issue_date.isoformat(),
                'due_date': record.due_date.isoformat(),
                'return_date': record.return_date.isoformat() if record.return_date else None,
                'status': record.status,
                'fine_amount': float(record.fine_amount),
            }
            for record in member.borrow_records.select_related('book').order_by('-issue_date')[:20]
        ]
        return JsonResponse({
            'id': member.pk,
            'member_id': member.member_id,
            'name': member.name,
            'email': member.email,
            'phone_number': member.phone_number,
            'address': member.address,
            'membership_date': member.membership_date.isoformat() if member.membership_date else None,
            'borrow_history': borrow_history,
        })
    return HttpResponseNotAllowed(['GET'])
