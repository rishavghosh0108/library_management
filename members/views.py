import json

from django.contrib.auth.models import User
from django.db.models import Q
from django.http import JsonResponse, HttpResponseNotAllowed
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.crypto import get_random_string

from base.decorators import librarian_required, login_required
from .forms import MemberForm
from .models import Member

@login_required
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
        else:
            # allow passing 'Librarian' or 'Member' (human-friendly)
            mapping = {v.lower(): k for k, v in Member.UserRole.choices}
            rf = mapping.get(role_filter.lower())
            if rf:
                members = members.filter(role=rf)
    return render(request, 'members/member_list.html', {'members': members, 'query': query})

@login_required
@librarian_required
def member_add(request):
    form = MemberForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        member = form.save(commit=False)
        email = form.cleaned_data.get('email')
        name = form.cleaned_data.get('name') or 'member'
        random_password = get_random_string(12)
        user = User.objects.create_user(username=email, email=email, password=random_password)
        user.first_name = name
        user.save()

        member.user = user
        member.save()
        return redirect('members-list')

    return render(request, 'members/member_add.html', {'form': form})

@login_required
@librarian_required
def member_edit(request, pk):
    member = get_object_or_404(Member, pk=pk)
    form = MemberForm(request.POST or None, instance=member)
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
    borrow_records = member.borrow_records.select_related('book').order_by('-issue_date')[:10]
    return render(request, 'members/member_detail.html', {
        'member': member,
        'borrow_records': borrow_records,
    })

@login_required
def members_api(request):
    if request.method == 'GET':
        members = Member.objects.order_by('-created_at')
        payload = [
            {
                'id': m.pk,
                'member_id': m.member_id,
                'name': m.name,
                'email': m.email,
                'phone_number': m.phone_number,
                'membership_date': m.membership_date.isoformat() if m.membership_date else None,
            }
            for m in members
        ]
        return JsonResponse({'members': payload})
    return HttpResponseNotAllowed(['GET'])

@login_required
def member_detail_api(request, pk):
    member = get_object_or_404(Member, pk=pk)
    if request.method == 'GET':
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
