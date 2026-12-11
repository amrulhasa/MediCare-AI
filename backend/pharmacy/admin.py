from django.contrib import admin
from .models import Pharmacy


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