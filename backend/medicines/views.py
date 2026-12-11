
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from rest_framework.response import Response

from django.utils import timezone
from django.db.models import Sum, Q

from pharmacy.permissions import ApprovedPharmacyPermission

from .models import Medicine, MedicineBatch
from .serializers import (
    MedicineSerializer,
    MedicineBatchSerializer,
)
from .permissions import (
    MedicinePermission,
    MedicineBatchPermission,
)


class MedicineViewSet(viewsets.ModelViewSet):

    serializer_class = MedicineSerializer

    permission_classes = [
        IsAuthenticated,
        ApprovedPharmacyPermission,
        MedicinePermission,
    ]

    def get_queryset(self):

        user = self.request.user

        queryset = Medicine.objects.filter(
            pharmacy_id=user.pharmacy_id
        )

        # Normal listing shows only active medicines.
        # Detail access includes archived medicines so they can be restored.
        if self.action == 'list':
            queryset = queryset.filter(is_active=True)

        return queryset

    def perform_create(self, serializer):

        serializer.save(
            pharmacy=self.request.user.pharmacy
        )


class MedicineBatchViewSet(viewsets.ModelViewSet):

    serializer_class = MedicineBatchSerializer

    permission_classes = [
        IsAuthenticated,
        ApprovedPharmacyPermission,
        MedicineBatchPermission,
    ]

    def get_queryset(self):

        user = self.request.user

        queryset = MedicineBatch.objects.filter(
            medicine__pharmacy_id=user.pharmacy_id
        ).select_related('medicine')

        # Normal listing shows only active batches.
        # Detail access includes archived batches for restoration.
        if self.action == 'list':
            queryset = queryset.filter(is_active=True)

        return queryset


class ExpiryAlertView(APIView):

    permission_classes = [
        IsAuthenticated,
        ApprovedPharmacyPermission,
        MedicineBatchPermission,
    ]

    def get(self, request):

        today = timezone.localdate()

        batches = MedicineBatch.objects.filter(
            medicine__pharmacy_id=request.user.pharmacy_id,
            medicine__is_active=True,
            is_active=True,
            quantity__gt=0,
        ).select_related('medicine')

        alerts = []

        for batch in batches:

            days_left = (batch.expiry_date - today).days

            if days_left < 0:
                batch_status = 'expired'

            elif days_left <= 30:
                batch_status = 'expiring_soon'

            elif days_left <= 90:
                batch_status = 'expiring_within_90_days'

            else:
                batch_status = 'safe'

            alerts.append({
                'medicine_name': batch.medicine.name,
                'batch_number': batch.batch_number,
                'expiry_date': batch.expiry_date,
                'quantity': batch.quantity,
                'days_left': days_left,
                'status': batch_status,
            })

        return Response(alerts)


class LowStockAlertView(APIView):

    permission_classes = [
        IsAuthenticated,
        ApprovedPharmacyPermission,
        MedicinePermission,
    ]

    def get(self, request):

        today = timezone.localdate()

        medicines = Medicine.objects.filter(
            pharmacy_id=request.user.pharmacy_id,
            is_active=True,
        ).annotate(
            current_stock=Sum(
                'batches__quantity',
                filter=Q(
                    batches__is_active=True,
                    batches__expiry_date__gte=today,
                )
            )
        )

        alerts = []

        for medicine in medicines:

            current_stock = medicine.current_stock or 0

            if current_stock <= medicine.reorder_level:

                alerts.append({
                    'medicine_name': medicine.name,
                    'current_stock': current_stock,
                    'reorder_level': medicine.reorder_level,
                    'status': 'low_stock',
                })

        return Response(alerts)
