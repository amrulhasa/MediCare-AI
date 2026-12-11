
from rest_framework.permissions import BasePermission


class NotificationPermission(BasePermission):

    allowed_roles = [
        'pharmacy_owner',
        'manager',
        'pharmacist',
        'cashier',
        'inventory_manager',
        'accountant',
    ]

    def has_permission(self, request, view):

        user = request.user

        if not user.is_authenticated:
            return False

        if user.role == 'platform_admin':
            return False

        if not user.pharmacy_id:
            return False

        return user.role in self.allowed_roles

    def has_object_permission(self, request, view, obj):

        user = request.user

        return (
            obj.pharmacy_id == user.pharmacy_id
            and obj.recipient_id == user.id
        )
