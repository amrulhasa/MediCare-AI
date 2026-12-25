
from django.db import transaction

from rest_framework import viewsets, status, mixins
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from .models import Pharmacy, PharmacyAuditLog
from .serializers import (
    PharmacySerializer,
    PharmacyAuditLogSerializer,
)
from .permissions import (
    PharmacyPermission,
    PlatformAdminAuditPermission,
)

class PharmacyViewSet(viewsets.ModelViewSet):

    serializer_class = PharmacySerializer

    permission_classes = [
        IsAuthenticated,
        PharmacyPermission,
    ]

    def get_queryset(self):
        user = self.request.user

        # Platform Admin can view pharmacy registration records.
        # Pharmacy operational data is not exposed here.
        if user.role == 'platform_admin':
            return Pharmacy.objects.all()

        # Other users can only access their own pharmacy.
        if user.pharmacy_id:
            return Pharmacy.objects.filter(
                id=user.pharmacy_id
            )

        return Pharmacy.objects.none()

    def _update_pharmacy_status(
        self,
        pharmacy_id,
        allowed_status,
        new_status,
        error_message,
        success_message
    ):

        with transaction.atomic():

            pharmacy = Pharmacy.objects.select_for_update().get(
                pk=pharmacy_id
            )

            # Validate the current status before transition.
            if pharmacy.status != allowed_status:
                return Response(
                    {"error": error_message},
                    status=status.HTTP_400_BAD_REQUEST
                )

            old_status = pharmacy.status

            pharmacy.status = new_status

            update_fields = ['status']

            # A pharmacy becomes verified only after approval.
            if new_status == 'approved':
                pharmacy.is_verified = True
                update_fields.append('is_verified')

            pharmacy.save(
                update_fields=update_fields
            )

            # Record the successful administrative action.
            PharmacyAuditLog.objects.create(
                actor=self.request.user,
                pharmacy=pharmacy,
                action=self.action,
                old_status=old_status,
                new_status=new_status,
            )

        return Response({
            "message": success_message,
            "pharmacy_id": pharmacy.id,
            "status": pharmacy.status,
            "is_verified": pharmacy.is_verified,
        })

    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):

        pharmacy = self.get_object()

        return self._update_pharmacy_status(
            pharmacy.pk,
            'pending',
            'approved',
            "Only pending pharmacies can be approved.",
            "Pharmacy approved successfully."
        )

    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):

        pharmacy = self.get_object()

        return self._update_pharmacy_status(
            pharmacy.pk,
            'pending',
            'rejected',
            "Only pending pharmacies can be rejected.",
            "Pharmacy rejected successfully."
        )

    @action(detail=True, methods=['post'])
    def suspend(self, request, pk=None):

        pharmacy = self.get_object()

        return self._update_pharmacy_status(
            pharmacy.pk,
            'approved',
            'suspended',
            "Only approved pharmacies can be suspended.",
            "Pharmacy suspended successfully."
        )

    @action(detail=True, methods=['post'])
    def reactivate(self, request, pk=None):

        pharmacy = self.get_object()

        return self._update_pharmacy_status(
            pharmacy.pk,
            'suspended',
            'approved',
            "Only suspended pharmacies can be reactivated.",
            "Pharmacy reactivated successfully."
        )


class PharmacyAuditLogViewSet(
    mixins.ListModelMixin,
    viewsets.GenericViewSet
):

    serializer_class = PharmacyAuditLogSerializer

    permission_classes = [
        IsAuthenticated,
        PlatformAdminAuditPermission,
    ]

    def get_queryset(self):

        return (
            PharmacyAuditLog.objects
            .select_related('pharmacy', 'actor')
            .all()
            .order_by('-created_at')
        )
