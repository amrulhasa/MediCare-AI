
from django.db import models
from django.conf import settings
from pharmacy.models import Pharmacy


class Notification(models.Model):

    NOTIFICATION_TYPES = (
        ('low_stock', 'Low Stock'),
        ('expiry', 'Medicine Expired'),
        ('expiring_soon', 'Expiring Soon'),
        ('purchase', 'Purchase Update'),
        ('system', 'System Notification'),
    )

    pharmacy = models.ForeignKey(
        Pharmacy,
        on_delete=models.PROTECT,
        related_name='notifications'
    )

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='notifications'
    )

    notification_type = models.CharField(
        max_length=30,
        choices=NOTIFICATION_TYPES
    )

    title = models.CharField(max_length=200)

    message = models.TextField()

    is_read = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title
