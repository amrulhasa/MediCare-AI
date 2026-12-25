
from django.conf import settings
from django.db import models
from django.db.models.functions import Lower


class Pharmacy(models.Model):

    STATUS_CHOICES = (
        ('pending', 'Pending Approval'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('suspended', 'Suspended'),
    )

    name = models.CharField(max_length=200)

    owner_name = models.CharField(max_length=150)

    email = models.EmailField()

    phone = models.CharField(max_length=20)

    address = models.TextField()

    registration_date = models.DateTimeField(auto_now_add=True)

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending'
    )

    is_verified = models.BooleanField(default=False)

    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                Lower('email'),
                name='unique_pharmacy_email_case_insensitive'
            ),
        ]

    def __str__(self):
        return self.name


class PharmacyAuditLog(models.Model):

    ACTION_CHOICES = (
        ('approve', 'Pharmacy Approved'),
        ('reject', 'Pharmacy Rejected'),
        ('suspend', 'Pharmacy Suspended'),
        ('reactivate', 'Pharmacy Reactivated'),
    )

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='pharmacy_audit_logs'
    )

    pharmacy = models.ForeignKey(
        Pharmacy,
        on_delete=models.PROTECT,
        related_name='audit_logs'
    )

    action = models.CharField(
        max_length=20,
        choices=ACTION_CHOICES
    )

    old_status = models.CharField(max_length=20)

    new_status = models.CharField(max_length=20)

    created_at = models.DateTimeField(
        auto_now_add=True,
        db_index=True
    )

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Pharmacy Audit Log'
        verbose_name_plural = 'Pharmacy Audit Logs'

    def __str__(self):
        return (
            f"{self.action}: {self.pharmacy.name} "
            f"({self.old_status} → {self.new_status})"
        )
