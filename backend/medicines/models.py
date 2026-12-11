
from django.db import models
from django.db.models import Q
from pharmacy.models import Pharmacy


class Medicine(models.Model):

    pharmacy = models.ForeignKey(
        Pharmacy,
        on_delete=models.CASCADE,
        related_name='medicines'
    )

    name = models.CharField(max_length=200)
    generic_name = models.CharField(max_length=200)
    brand_name = models.CharField(max_length=150)
    category = models.CharField(max_length=100)

    unit_price = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    reorder_level = models.PositiveIntegerField(default=10)

    description = models.TextField(
        blank=True,
        null=True
    )

    # Soft delete / archive
    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(unit_price__gte=0),
                name='medicine_unit_price_nonnegative'
            ),
        ]

    def __str__(self):
        return self.name


class MedicineBatch(models.Model):

    medicine = models.ForeignKey(
        Medicine,
        on_delete=models.PROTECT,
        related_name='batches'
    )

    batch_number = models.CharField(max_length=100)

    manufacturing_date = models.DateField()
    expiry_date = models.DateField()

    quantity = models.PositiveIntegerField(default=0)

    purchase_price = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    selling_price = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    # Soft delete / archive
    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['medicine', 'batch_number'],
                name='unique_medicine_batch'
            ),

            models.CheckConstraint(
                condition=Q(expiry_date__gt=models.F('manufacturing_date')),
                name='batch_expiry_after_manufacturing'
            ),

            models.CheckConstraint(
                condition=Q(purchase_price__gte=0),
                name='batch_purchase_price_nonnegative'
            ),

            models.CheckConstraint(
                condition=Q(selling_price__gte=0),
                name='batch_selling_price_nonnegative'
            ),

            models.CheckConstraint(
                condition=Q(selling_price__gte=models.F('purchase_price')),
                name='batch_selling_gte_purchase'
            ),
        ]

    def __str__(self):
        return f"{self.medicine.name} - {self.batch_number}"
