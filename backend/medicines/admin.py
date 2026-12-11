
from django.contrib import admin
from .models import Medicine, MedicineBatch


@admin.register(Medicine)
class MedicineAdmin(admin.ModelAdmin):
    list_display = (
        'name',
        'generic_name',
        'brand_name',
        'category',
        'unit_price',
        'pharmacy',
    )
    list_filter = ('category', 'pharmacy')
    search_fields = ('name', 'generic_name', 'brand_name')


@admin.register(MedicineBatch)
class MedicineBatchAdmin(admin.ModelAdmin):
    list_display = (
        'medicine',
        'batch_number',
        'manufacturing_date',
        'expiry_date',
        'quantity',
        'purchase_price',
        'selling_price',
    )
    list_filter = ('expiry_date', 'medicine')
    search_fields = ('batch_number', 'medicine__name')
