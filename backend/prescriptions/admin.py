
from django.contrib import admin

from .models import (
    Prescription,
    PrescriptionItem,
    PrescriptionRevision,
)


class PrescriptionItemInline(admin.TabularInline):
    model = PrescriptionItem
    extra = 0
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def get_readonly_fields(self, request, obj=None):
        return [
            field.name
            for field in self.model._meta.fields
        ]


@admin.register(Prescription)
class PrescriptionAdmin(admin.ModelAdmin):

    list_display = (
        'id',
        'customer',
        'doctor_name',
        'prescription_date',
        'pharmacy',
        'created_by',
    )

    list_filter = ('prescription_date',)

    search_fields = (
        'customer__name',
        'doctor_name',
    )

    inlines = [PrescriptionItemInline]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return True

    def has_delete_permission(self, request, obj=None):
        return False

    def get_readonly_fields(self, request, obj=None):
        return [
            field.name
            for field in self.model._meta.fields
        ]


@admin.register(PrescriptionItem)
class PrescriptionItemAdmin(admin.ModelAdmin):

    list_display = (
        'medicine_name',
        'dosage',
        'duration',
        'quantity',
        'prescription',
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return True

    def has_delete_permission(self, request, obj=None):
        return False

    def get_readonly_fields(self, request, obj=None):
        return [
            field.name
            for field in self.model._meta.fields
        ]


@admin.register(PrescriptionRevision)
class PrescriptionRevisionAdmin(admin.ModelAdmin):

    list_display = (
        'prescription',
        'revision_number',
        'changed_by',
        'changed_at',
    )

    list_filter = ('changed_at',)

    search_fields = (
        'prescription__doctor_name',
        'prescription__customer__name',
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return True

    def has_delete_permission(self, request, obj=None):
        return False

    def get_readonly_fields(self, request, obj=None):
        return [
            field.name
            for field in self.model._meta.fields
        ]
