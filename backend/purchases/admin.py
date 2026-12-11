from django.contrib import admin
from .models import Purchase, PurchaseItem


class PurchaseItemInline(admin.TabularInline):
    model = PurchaseItem
    extra = 1


@admin.register(Purchase)
class PurchaseAdmin(admin.ModelAdmin):
    list_display = (
        'invoice_number',
        'supplier',
        'pharmacy',
        'total_amount',
        'status',
        'purchase_date',
    )

    list_filter = ('status', 'purchase_date')
    search_fields = ('invoice_number', 'supplier__name')
    inlines = [PurchaseItemInline]


@admin.register(PurchaseItem)
class PurchaseItemAdmin(admin.ModelAdmin):
    list_display = (
        'medicine',
        'batch_number',
        'quantity',
        'purchase_price',
        'selling_price',
    )