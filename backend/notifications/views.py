from rest_framework import viewsets, mixins
from rest_framework.permissions import IsAuthenticated

from pharmacy.permissions import ApprovedPharmacyPermission

from .models import Notification
from .serializers import NotificationSerializer
from .permissions import NotificationPermission


class NotificationViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet
):

    serializer_class = NotificationSerializer

    permission_classes = [
        IsAuthenticated,
        ApprovedPharmacyPermission,
        NotificationPermission,
    ]

    http_method_names = ['get', 'patch', 'head', 'options']

    def get_queryset(self):

        return Notification.objects.filter(
            pharmacy_id=self.request.user.pharmacy_id,
            recipient=self.request.user
        )