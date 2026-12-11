
from django.db import models
from django.conf import settings
from django.utils import timezone
from pharmacy.models import Pharmacy
from suppliers.models import Supplier
from medicines.models import Medicine


class Purchase(models.Model):

    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    )

    pharmacy = models.ForeignKey(
        Pharmacy,
        on_delete=models.CASCADE,
        related_name='purchases'
    )

    supplier = models.ForeignKey(
        Supplier,
        on_delete=models.PROTECT,
        related_name='purchases'
    )

    invoice_number = models.CharField(max_length=100)

    purchased_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='purchases'
    )

    total_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending'
    )

    purchase_date = models.DateField(default=timezone.localdate)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('pharmacy', 'invoice_number')
        ordering = ['-created_at']
        constraints = [
            models.CheckConstraint(
                condition=models.Q(total_amount__gte=0),
                name='purchase_total_nonnegative'
            ),
        ]

    def __str__(self):
        return self.invoice_number


class PurchaseItem(models.Model):

    purchase = models.ForeignKey(
        Purchase,
        on_delete=models.CASCADE,
        related_name='items'
    )

    medicine = models.ForeignKey(
        Medicine,
        on_delete=models.PROTECT,
        related_name='purchase_items'
    )

    batch_number = models.CharField(max_length=100)

    manufacturing_date = models.DateField()
    expiry_date = models.DateField()

    quantity = models.PositiveIntegerField()

    purchase_price = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    selling_price = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    subtotal = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(quantity__gt=0),
                name='purchase_item_quantity_positive'
            ),
            models.CheckConstraint(
                condition=models.Q(purchase_price__gte=0),
                name='purchase_item_purchase_price_nonnegative'
            ),
            models.CheckConstraint(
                condition=models.Q(selling_price__gte=0),
                name='purchase_item_selling_price_nonnegative'
            ),
            models.CheckConstraint(
                condition=models.Q(selling_price__gte=models.F('purchase_price')),
                name='purchase_item_selling_gte_purchase'
            ),
            models.CheckConstraint(
                condition=models.Q(expiry_date__gt=models.F('manufacturing_date')),
                name='purchase_item_expiry_after_manufacturing'
            ),
            models.CheckConstraint(
                condition=models.Q(subtotal__gte=0),
                name='purchase_item_subtotal_nonnegative'
            ),
        ]

    def __str__(self):
        return f"{self.medicine.name} - {self.quantity}"
