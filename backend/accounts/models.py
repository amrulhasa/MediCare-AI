
from django.db import models
from django.db.models.functions import Lower
from django.contrib.auth.models import AbstractUser


class User(AbstractUser):

    ROLE_CHOICES = (
        ('platform_admin', 'Platform Super Admin'),
        ('pharmacy_owner', 'Pharmacy Owner'),
        ('manager', 'Manager'),
        ('pharmacist', 'Pharmacist'),
        ('cashier', 'Cashier'),
        ('inventory_manager', 'Inventory Manager'),
        ('accountant', 'Accountant'),
    )

    role = models.CharField(
        max_length=30,
        choices=ROLE_CHOICES,
        default='pharmacy_owner'
    )

    phone = models.CharField(
        max_length=20,
        blank=True,
        null=True
    )
    is_email_verified = models.BooleanField(default=True)

    pharmacy = models.ForeignKey(
        'pharmacy.Pharmacy',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='users'
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                Lower('username'),
                name='unique_username_case_insensitive'
            ),
            models.UniqueConstraint(
                Lower('email'),
                condition=~models.Q(email=''),
                name='unique_user_email_case_insensitive'
            ),
        ]

    def __str__(self):
        return self.username
