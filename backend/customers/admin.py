
from django.contrib import admin
from .models import Customer


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):

    list_display = (
        'id',
        'name',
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
        'phone',
        'email',
    )
