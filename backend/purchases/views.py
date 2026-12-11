
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import ValidationError

from django.db import transaction
from django.db.models import F
from django.utils import timezone

from .models import Purchase
from .serializers import PurchaseSerializer
from .permissions import PurchasePermission

from pharmacy.permissions import ApprovedPharmacyPermission
from medicines.models import Medicine, MedicineBatch
from notifications.services import create_purchase_notification


class PurchaseViewSet(viewsets.ModelViewSet):

    serializer_class = PurchaseSerializer

    permission_classes = [
        IsAuthenticated,
        ApprovedPharmacyPermission,
        PurchasePermission,
    ]

    def get_queryset(self):

        return Purchase.objects.filter(
            pharmacy_id=self.request.user.pharmacy_id
        ).select_related(
            'supplier',
            'purchased_by'
        ).prefetch_related(
            'items'
        )

    @action(detail=True, methods=['post'])
    def complete(self, request, pk=None):

        today = timezone.localdate()

        with transaction.atomic():

            # STEP 1: Lock purchase.
            purchase = Purchase.objects.select_for_update().filter(
                pk=pk,
                pharmacy_id=request.user.pharmacy_id
            ).first()

            if not purchase:
                return Response(
                    {'error': 'Purchase not found.'},
                    status=status.HTTP_404_NOT_FOUND
                )

            # STEP 2: Prevent duplicate completion.
            if purchase.status != 'pending':
                raise ValidationError({
                    'error': 'Only pending purchases can be completed.'
                })

            # STEP 3: Retrieve purchase items.
            items = list(
                purchase.items.all().order_by('id')
            )

            if not items:
                raise ValidationError({
                    'error': 'Purchase must contain at least one item.'
                })

            # STEP 4: Lock medicines in deterministic order.
            medicine_ids = sorted({
                item.medicine_id for item in items
            })

            locked_medicines = {
                medicine.id: medicine
                for medicine in (
                    Medicine.objects.select_for_update()
                    .filter(
                        id__in=medicine_ids,
                        pharmacy_id=purchase.pharmacy_id,
                        is_active=True,
                    )
                    .order_by('id')
                )
            }

            if len(locked_medicines) != len(medicine_ids):
                raise ValidationError({
                    'error': (
                        'One or more medicines are unavailable, '
                        'archived, or do not belong to this pharmacy.'
                    )
                })

            # STEP 5: Validate and group duplicate batches.
            grouped_items = {}

            for item in items:

                medicine = locked_medicines.get(item.medicine_id)

                if not medicine:
                    raise ValidationError({
                        'error': 'Medicine does not belong to this pharmacy.'
                    })

                if not medicine.is_active:
                    raise ValidationError({
                        'error': (
                            f'Cannot complete purchase for archived medicine: '
                            f'{medicine.name}.'
                        )
                    })

                if item.quantity <= 0:
                    raise ValidationError({
                        'error': 'Quantity must be greater than zero.'
                    })

                if item.expiry_date <= item.manufacturing_date:
                    raise ValidationError({
                        'error': (
                            f'Invalid dates for batch: {item.batch_number}'
                        )
                    })

                # Reject expired batches.
                if item.expiry_date < today:
                    raise ValidationError({
                        'error': (
                            f'Cannot add expired medicine batch to inventory: '
                            f'{item.batch_number}.'
                        )
                    })

                if item.purchase_price < 0 or item.selling_price < 0:
                    raise ValidationError({
                        'error': 'Batch prices cannot be negative.'
                    })

                if item.selling_price < item.purchase_price:
                    raise ValidationError({
                        'error': (
                            'Selling price cannot be lower than purchase price.'
                        )
                    })

                key = (
                    medicine.id,
                    item.batch_number
                )

                details = (
                    item.manufacturing_date,
                    item.expiry_date,
                    item.purchase_price,
                    item.selling_price,
                )

                if key not in grouped_items:

                    grouped_items[key] = {
                        'medicine': medicine,
                        'batch_number': item.batch_number,
                        'details': details,
                        'quantity': item.quantity,
                    }

                else:

                    existing_details = grouped_items[key]['details']

                    if existing_details != details:
                        raise ValidationError({
                            'items': (
                                f'Inconsistent details for batch: '
                                f'{item.batch_number}'
                            )
                        })

                    grouped_items[key]['quantity'] += item.quantity

            # STEP 6: Lock existing batches in deterministic order.
            existing_batches = {}

            for key in sorted(grouped_items):

                data = grouped_items[key]

                batch = (
                    MedicineBatch.objects.select_for_update()
                    .filter(
                        medicine_id=data['medicine'].id,
                        batch_number=data['batch_number'],
                    )
                    .first()
                )

                existing_batches[key] = batch

                if batch:

                    if not batch.is_active:
                        raise ValidationError({
                            'error': (
                                f'Cannot update archived batch: '
                                f'{data["batch_number"]}.'
                            )
                        })

                    batch_details = (
                        batch.manufacturing_date,
                        batch.expiry_date,
                        batch.purchase_price,
                        batch.selling_price,
                    )

                    if batch_details != data['details']:
                        raise ValidationError({
                            'items': (
                                f'Batch details do not match: '
                                f'{data["batch_number"]}'
                            )
                        })

            # STEP 7: Update or create batches.
            for key in sorted(grouped_items):

                data = grouped_items[key]
                batch = existing_batches[key]

                if batch:

                    MedicineBatch.objects.filter(
                        pk=batch.pk,
                        is_active=True,
                    ).update(
                        quantity=F('quantity') + data['quantity']
                    )

                else:

                    MedicineBatch.objects.create(
                        medicine=data['medicine'],
                        batch_number=data['batch_number'],
                        manufacturing_date=data['details'][0],
                        expiry_date=data['details'][1],
                        purchase_price=data['details'][2],
                        selling_price=data['details'][3],
                        quantity=data['quantity'],
                        is_active=True,
                    )

            # STEP 8: Mark purchase completed.
            purchase.status = 'completed'

            purchase.save(
                update_fields=[
                    'status',
                    'updated_at',
                ]
            )

            # STEP 9: Notify after successful database commit.
            transaction.on_commit(
                lambda: create_purchase_notification(
                    purchase,
                    'completed',
                ),
                robust=True,
            )

        return Response(
            {
                'message': (
                    'Purchase completed successfully. Stock updated.'
                ),
                'purchase_id': purchase.id,
                'status': purchase.status,
            },
            status=status.HTTP_200_OK
        )

    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):

        with transaction.atomic():

            # Lock purchase before changing status.
            purchase = Purchase.objects.select_for_update().filter(
                pk=pk,
                pharmacy_id=request.user.pharmacy_id
            ).first()

            if not purchase:
                return Response(
                    {'error': 'Purchase not found.'},
                    status=status.HTTP_404_NOT_FOUND
                )

            if purchase.status != 'pending':
                raise ValidationError({
                    'error': 'Only pending purchases can be cancelled.'
                })

            purchase.status = 'cancelled'

            purchase.save(
                update_fields=[
                    'status',
                    'updated_at',
                ]
            )

            # Notify after successful database commit.
            transaction.on_commit(
                lambda: create_purchase_notification(
                    purchase,
                    'cancelled',
                ),
                robust=True,
            )

        return Response(
            {
                'message': 'Purchase cancelled successfully.',
                'purchase_id': purchase.id,
                'status': purchase.status,
            },
            status=status.HTTP_200_OK
        )
