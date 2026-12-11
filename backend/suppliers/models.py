
from django.db import models
from django.db.models import UniqueConstraint
from pharmacy.models import Pharmacy


class Supplier(models.Model):

    pharmacy = models.ForeignKey(
        Pharmacy,
        on_delete=models.CASCADE,
        related_name='suppliers'
    )

    name = models.CharField(max_length=200)

    contact_person = models.CharField(
        max_length=150,
        blank=True,
        null=True
    )

    phone = models.CharField(max_length=20)

    email = models.EmailField(
        blank=True,
        null=True
    )

    address = models.TextField(
        blank=True,
        null=True
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            UniqueConstraint(
                fields=['pharmacy', 'phone'],
                name='unique_supplier_phone_per_pharmacy'
            )
        ]
        ordering = ['-created_at']

    def __str__(self):
        return self.name
