
from django.db import IntegrityError, transaction

from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.exceptions import ValidationError
from rest_framework.exceptions import PermissionDenied

from pharmacy.permissions import ApprovedPharmacyPermission

from .models import Customer
from .serializers import CustomerSerializer
from .permissions import CustomerPermission


class CustomerViewSet(viewsets.ModelViewSet):

    serializer_class = CustomerSerializer

    permission_classes = [
        IsAuthenticated,
        ApprovedPharmacyPermission,
        CustomerPermission,
    ]
    def get_queryset(self):

        queryset = Customer.objects.filter(
            pharmacy_id=self.request.user.pharmacy_id
        )

        if self.action == 'list':

            status = self.request.query_params.get('status')

            if status == 'archived':

                if self.request.user.role not in [
                    'pharmacy_owner',
                    'manager',
                ]:
                    raise PermissionDenied(
                        "You do not have permission to view archived customers."
                    )

                queryset = queryset.filter(is_active=False)

            else:
                queryset = queryset.filter(is_active=True)

        return queryset
    def perform_create(self, serializer):

        try:
            with transaction.atomic():
                serializer.save(
                    pharmacy=self.request.user.pharmacy
                )

        except IntegrityError:
            raise ValidationError({
                "phone": [
                    "A customer with this phone number already exists in your pharmacy."
                ]
            })

    def perform_update(self, serializer):

        try:
            with transaction.atomic():
                serializer.save()

        except IntegrityError:
            raise ValidationError({
                "phone": [
                    "A customer with this phone number already exists in your pharmacy."
                ]
            })

    @action(detail=True, methods=['post'])
    def archive(self, request, pk=None):

        customer = self.get_object()

        if not customer.is_active:
            raise ValidationError(
                "Customer is already archived."
            )

        customer.is_active = False
        customer.save(update_fields=['is_active', 'updated_at'])

        return Response({
            "message": "Customer archived successfully."
        })

    @action(detail=True, methods=['post'])
    def restore(self, request, pk=None):

        customer = self.get_object()

        if customer.is_active:
            raise ValidationError(
                "Customer is already active."
            )

        customer.is_active = True
        customer.save(update_fields=['is_active', 'updated_at'])

        return Response({
            "message": "Customer restored successfully."
        })
