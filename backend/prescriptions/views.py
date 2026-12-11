
from rest_framework import status, viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import (
    MultiPartParser,
    FormParser,
    JSONParser,
)
from rest_framework.response import Response

from pharmacy.permissions import ApprovedPharmacyPermission

from .models import Prescription
from .serializers import PrescriptionSerializer
from .permissions import PrescriptionPermission


class PrescriptionViewSet(viewsets.ModelViewSet):

    serializer_class = PrescriptionSerializer

    permission_classes = [
        IsAuthenticated,
        ApprovedPharmacyPermission,
        PrescriptionPermission,
    ]

    parser_classes = [
        MultiPartParser,
        FormParser,
        JSONParser,
    ]

    def get_queryset(self):

        user = self.request.user

        # Safe fallback for users without a pharmacy.
        if not user.is_authenticated or not user.pharmacy_id:
            return Prescription.objects.none()

        # Strict pharmacy-level tenant isolation.
        return (
            Prescription.objects
            .filter(pharmacy_id=user.pharmacy_id)
            .select_related(
                'customer',
                'created_by',
            )
            .prefetch_related('items')
            .order_by(
                '-prescription_date',
                '-created_at',
            )
        )

    def destroy(self, request, *args, **kwargs):
        """
        Prevent permanent deletion of prescription records.
        """

        return Response(
            {
                "detail": "Deleting prescriptions is not allowed."
            },
            status=status.HTTP_405_METHOD_NOT_ALLOWED,
        )
