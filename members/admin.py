from django.contrib import admin
from .models import Member


@admin.register(Member)
class MemberAdmin(admin.ModelAdmin):
    list_display = ('member_id', 'name', 'email', 'phone_number', 'role', 'membership_date', 'created_at')
    list_filter = ('role', 'membership_date', 'created_at')
    search_fields = ('name', 'email', 'member_id', 'phone_number')
    readonly_fields = ('member_id', 'created_at', 'updated_at')
    fieldsets = (
        ('Member Information', {
            'fields': ('member_id', 'name', 'email', 'phone_number', 'address')
        }),
        ('System Information', {
            'fields': ('role', 'membership_date', 'user', 'created_at', 'updated_at')
        }),
    )