
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import ValidationError

from django.db import IntegrityError, transaction

from pharmacy.permissions import ApprovedPharmacyPermission

from .models import Supplier
from .serializers import SupplierSerializer
from .permissions import SupplierPermission


class SupplierViewSet(viewsets.ModelViewSet):

    serializer_class = SupplierSerializer

    permission_classes = [
        IsAuthenticated,
        ApprovedPharmacyPermission,
        SupplierPermission,
    ]

    def get_queryset(self):
        return Supplier.objects.filter(
            pharmacy_id=self.request.user.pharmacy_id
        )

    def perform_create(self, serializer):
        try:
            with transaction.atomic():
                serializer.save(
                    pharmacy=self.request.user.pharmacy
                )

        except IntegrityError:
            phone = serializer.validated_data.get("phone")

            if Supplier.objects.filter(
                pharmacy_id=self.request.user.pharmacy_id,
                phone=phone
            ).exists():
                raise ValidationError({
                    "phone": [
                        "A supplier with this phone number already exists in your pharmacy."
                    ]
                })

            raise
