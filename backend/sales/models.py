
from django.db import models
from django.conf import settings

from pharmacy.models import Pharmacy
from medicines.models import Medicine, MedicineBatch


class Sale(models.Model):

    PAYMENT_METHOD_CHOICES = (
        ('cash', 'Cash'),
        ('card', 'Card'),
        ('mobile_banking', 'Mobile Banking'),
    )

    pharmacy = models.ForeignKey(
        Pharmacy,
        on_delete=models.CASCADE,
        related_name='sales'
    )

    invoice_number = models.CharField(max_length=100)

    sold_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='sales'
    )

    customer_name = models.CharField(
        max_length=150,
        blank=True,
        null=True
    )

    customer_phone = models.CharField(
        max_length=20,
        blank=True,
        null=True
    )

    total_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )

    payment_method = models.CharField(
        max_length=20,
        choices=PAYMENT_METHOD_CHOICES,
        default='cash'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('pharmacy', 'invoice_number')

        constraints = [
            models.CheckConstraint(
                condition=models.Q(total_amount__gte=0),
                name='sale_total_amount_non_negative'
            ),
        ]

    def __str__(self):
        return self.invoice_number


class SaleItem(models.Model):

    sale = models.ForeignKey(
        Sale,
        on_delete=models.CASCADE,
        related_name='items'
    )

    medicine = models.ForeignKey(
        Medicine,
        on_delete=models.PROTECT,
        related_name='sale_items'
    )

    batch = models.ForeignKey(
        MedicineBatch,
        on_delete=models.PROTECT,
        related_name='sale_items'
    )

    quantity = models.PositiveIntegerField()

    unit_price = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    # Snapshot of batch purchase price at the time of sale.
    # Nullable temporarily for safe migration of existing records.
    purchase_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True
    )

    subtotal = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(quantity__gt=0),
                name='sale_item_quantity_positive'
            ),
            models.CheckConstraint(
                condition=models.Q(unit_price__gte=0),
                name='sale_item_unit_price_non_negative'
            ),
            models.CheckConstraint(
                condition=models.Q(subtotal__gte=0),
                name='sale_item_subtotal_non_negative'
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(purchase_price__isnull=True)
                    | models.Q(purchase_price__gte=0)
                ),
                name='sale_item_purchase_price_non_negative'
            ),
        ]

    def __str__(self):
        return f"{self.medicine.name} - {self.quantity}"
