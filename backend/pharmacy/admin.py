
from django.contrib import admin

from .models import Pharmacy, PharmacyAuditLog


@admin.register(Pharmacy)
class PharmacyAdmin(admin.ModelAdmin):

    list_display = (
        'name',
        'owner_name',
        'email',
        'phone',
        'is_verified',
        'is_active',
    )

    list_filter = (
        'is_verified',
        'is_active',
    )

    search_fields = (
        'name',
        'owner_name',
        'email',
    )


@admin.register(PharmacyAuditLog)
class PharmacyAuditLogAdmin(admin.ModelAdmin):

    list_display = (
        'id',
        'pharmacy',
        'actor',
        'action',
        'old_status',
        'new_status',
        'created_at',
    )

    list_filter = (
        'action',
        'old_status',
        'new_status',
        'created_at',
    )

    search_fields = (
        'pharmacy__name',
        'actor__username',
    )

    readonly_fields = (
        'actor',
        'pharmacy',
        'action',
        'old_status',
        'new_status',
        'created_at',
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
