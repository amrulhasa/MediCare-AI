from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):

    list_display = (
        'username',
        'email',
        'role',
        'pharmacy',
        'is_active',
    )

    fieldsets = UserAdmin.fieldsets + (
        ('MediCare Information', {
            'fields': ('role', 'phone', 'pharmacy'),
        }),
    )

    add_fieldsets = UserAdmin.add_fieldsets + (
        ('MediCare Information', {
            'fields': ('email', 'role', 'phone', 'pharmacy'),
        }),
    )

    list_filter = (
        'role',
        'pharmacy',
        'is_active',
    )

    search_fields = (
        'username',
        'email',
        'phone',
    )