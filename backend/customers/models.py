
from django.db import models
from pharmacy.models import Pharmacy


class Customer(models.Model):

    pharmacy = models.ForeignKey(
        Pharmacy,
        on_delete=models.CASCADE,
        related_name='customers'
    )

    name = models.CharField(max_length=150)

    phone = models.CharField(max_length=20)

    email = models.EmailField(
        blank=True,
        null=True
    )

    address = models.TextField(
        blank=True,
        null=True
    )

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['pharmacy', 'phone'],
                name='unique_customer_phone_per_pharmacy'
            ),
        ]

        ordering = ['-created_at']

    def __str__(self):
        return self.name
