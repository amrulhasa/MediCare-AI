
from django.contrib import admin
from .models import Supplier


@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):

    list_display = (
        'id',
        'name',
        'contact_person',
        'phone',
        'email',
        'pharmacy',
        'created_at',
    )

    list_filter = (
        'pharmacy',
        'created_at',
    )

    search_fields = (
        'name',
        'contact_person',
        'phone',
        'email',
    )
