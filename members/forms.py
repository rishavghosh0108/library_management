from django import forms
from django.contrib.auth.models import User

from .models import Member


class MemberForm(forms.ModelForm):
    password = forms.CharField(
        required=False,
        widget=forms.PasswordInput(attrs={"class": "form-control", "placeholder": "Password"}),
        strip=False,
    )

    def __init__(self, *args, **kwargs):
        self.current_user = kwargs.pop('current_user', None)
        super().__init__(*args, **kwargs)

        if self.instance and getattr(self.instance, 'pk', None):
            self.fields['password'].required = False
            self.fields['password'].help_text = 'Leave blank to keep the existing password.'
        else:
            self.fields['password'].required = True

        # Only superadmins and librarians may assign the Librarian role.
        if self.current_user is not None:
            can_manage_librarian_role = bool(
                getattr(self.current_user, 'is_superuser', False)
                or (
                    getattr(self.current_user, 'member_profile', None) is not None
                    and self.current_user.member_profile.is_librarian()
                )
            )
        else:
            can_manage_librarian_role = False

        choices = list(Member.UserRole.choices)
        if not can_manage_librarian_role:
            choices = [choice for choice in choices if choice[0] != Member.UserRole.LIBRARIAN]
        self.fields['role'].choices = choices

    class Meta:
        model = Member
        fields = [
            "name",
            "email",
            "phone_number",
            "address",
            "membership_date",
            "role",
        ]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control", "placeholder": "Full Name"}),
            "email": forms.EmailInput(attrs={"class": "form-control", "placeholder": "Email address"}),
            "phone_number": forms.TextInput(attrs={"class": "form-control", "placeholder": "Phone number"}),
            "address": forms.Textarea(attrs={"class": "form-control", "placeholder": "Address", "rows": 3}),
            "membership_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "role": forms.Select(attrs={"class": "form-control"}),
        }

    def clean_role(self):
        role = self.cleaned_data.get('role')
        if role == Member.UserRole.LIBRARIAN:
            current_user = self.current_user
            can_assign_librarian = bool(
                getattr(current_user, 'is_superuser', False)
                or (
                    getattr(current_user, 'member_profile', None) is not None
                    and current_user.member_profile.is_librarian()
                )
            )
            if not can_assign_librarian:
                raise forms.ValidationError('Only superadmins and librarians can assign the Librarian role.')
        return role

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if not email:
            return email

        qs = User.objects.filter(email__iexact=email)
        try:
            linked_user = getattr(self.instance, 'user', None)
        except Exception:
            linked_user = None

        if linked_user and linked_user.pk:
            qs = qs.exclude(pk=linked_user.pk)

        if qs.exists():
            raise forms.ValidationError('This email is already registered to a user.')
        return email
