
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Sum, Q
from django.utils import timezone

from accounts.models import User
from medicines.models import Medicine, MedicineBatch
from .models import Notification


ALLOWED_ROLES = [
    'pharmacy_owner',
    'manager',
    'pharmacist',
    'cashier',
    'inventory_manager',
    'accountant',
]


PURCHASE_NOTIFICATION_ROLES = [
    'pharmacy_owner',
    'manager',
    'inventory_manager',
]


def create_notification(
    pharmacy,
    recipient,
    notification_type,
    title,
    message
):
    """
    Create a notification for an active staff member.

    Uses select_for_update() to serialize notification creation
    for the same recipient and prevent concurrent duplicates.
    """

    if not pharmacy.is_active or pharmacy.status != 'approved':
        return None

    with transaction.atomic():

        # Lock the recipient row.
        locked_recipient = (
            User.objects
            .select_for_update()
            .filter(pk=recipient.pk)
            .first()
        )

        if locked_recipient is None:
            raise ValidationError(
                'Notification recipient does not exist.'
            )

        # Validate recipient after acquiring the lock.
        if (
            not locked_recipient.is_active
            or locked_recipient.pharmacy_id != pharmacy.id
            or locked_recipient.role not in ALLOWED_ROLES
        ):
            raise ValidationError(
                'Notification recipient must be an active staff member '
                'of the specified pharmacy.'
            )

        today = timezone.localdate()

        # Check for an identical notification created today.
        existing = Notification.objects.filter(
            pharmacy=pharmacy,
            recipient=locked_recipient,
            notification_type=notification_type,
            title=title,
            message=message,
            created_at__date=today,
        ).exists()

        if existing:
            return None

        return Notification.objects.create(
            pharmacy=pharmacy,
            recipient=locked_recipient,
            notification_type=notification_type,
            title=title,
            message=message,
        )


def generate_pharmacy_notifications(pharmacy):
    """
    Generate low-stock, expired and expiring-soon notifications
    for all active staff members of an approved pharmacy.
    """

    if not pharmacy.is_active or pharmacy.status != 'approved':
        return

    today = timezone.localdate()

    users = User.objects.filter(
        pharmacy=pharmacy,
        role__in=ALLOWED_ROLES,
        is_active=True,
    )

    # Calculate valid stock, excluding inactive and expired batches.
    medicines = Medicine.objects.filter(
        pharmacy=pharmacy,
        is_active=True,
    ).annotate(
        current_stock=Sum(
            'batches__quantity',
            filter=Q(
                batches__is_active=True,
                batches__expiry_date__gte=today,
            ),
        )
    )

    # Generate low-stock notifications.
    for medicine in medicines:

        current_stock = medicine.current_stock or 0

        if current_stock <= medicine.reorder_level:

            title = f'Low Stock Alert: {medicine.name}'

            message = (
                f'{medicine.name} stock is {current_stock}. '
                f'Reorder level is {medicine.reorder_level}. '
                f'Please restock.'
            )

            for user in users:
                create_notification(
                    pharmacy=pharmacy,
                    recipient=user,
                    notification_type='low_stock',
                    title=title,
                    message=message,
                )

    # Find expired and soon-to-expire batches.
    batches = MedicineBatch.objects.filter(
        medicine__pharmacy=pharmacy,
        medicine__is_active=True,
        is_active=True,
        quantity__gt=0,
    ).select_related('medicine')

    for batch in batches:

        days_left = (batch.expiry_date - today).days

        if days_left < 0:

            notification_type = 'expiry'
            title = f'Expired Medicine: {batch.medicine.name}'

            message = (
                f'{batch.medicine.name}, batch '
                f'{batch.batch_number}, has expired.'
            )

        elif days_left <= 30:

            notification_type = 'expiring_soon'
            title = f'Expiry Alert: {batch.medicine.name}'

            message = (
                f'{batch.medicine.name}, batch '
                f'{batch.batch_number}, will expire in '
                f'{days_left} days.'
            )

        else:
            continue

        for user in users:
            create_notification(
                pharmacy=pharmacy,
                recipient=user,
                notification_type=notification_type,
                title=title,
                message=message,
            )


def create_purchase_notification(purchase, event):
    """
    Notify pharmacy owners, managers and inventory managers
    after a purchase is completed or cancelled.
    """

    if event not in ('completed', 'cancelled'):
        raise ValidationError(
            'Unsupported purchase notification event.'
        )

    pharmacy = purchase.pharmacy

    if not pharmacy.is_active or pharmacy.status != 'approved':
        return

    recipients = User.objects.filter(
        pharmacy=pharmacy,
        role__in=PURCHASE_NOTIFICATION_ROLES,
        is_active=True,
    )

    if event == 'completed':

        notification_type = 'purchase'
        title = f'Purchase Completed: #{purchase.id}'

        message = (
            f'Purchase #{purchase.id} has been completed successfully. '
            f'Invoice: {purchase.invoice_number}. '
            f'Supplier: {purchase.supplier.name}. '
            f'Total amount: {purchase.total_amount}.'
        )

    else:

        notification_type = 'purchase'
        title = f'Purchase Cancelled: #{purchase.id}'

        message = (
            f'Purchase #{purchase.id} has been cancelled. '
            f'Invoice: {purchase.invoice_number}. '
            f'Supplier: {purchase.supplier.name}. '
            f'Total amount: {purchase.total_amount}.'
        )

    for recipient in recipients:
        create_notification(
            pharmacy=pharmacy,
            recipient=recipient,
            notification_type=notification_type,
            title=title,
            message=message,
        )
