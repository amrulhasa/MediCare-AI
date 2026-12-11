
from rest_framework.permissions import BasePermission, SAFE_METHODS


class SupplierPermission(BasePermission):

    allowed_roles = [
        'pharmacy_owner',
        'manager',
        'inventory_manager',
    ]

    def has_permission(self, request, view):

        user = request.user

        if not user.is_authenticated:
            return False

        if user.role == 'platform_admin':
            return False

        if not user.pharmacy_id:
            return False

        if request.method == 'DELETE':
            return False

        return user.role in self.allowed_roles

    def has_object_permission(self, request, view, obj):

        user = request.user

        if user.pharmacy_id != obj.pharmacy_id:
            return False

        if request.method == 'DELETE':
            return False

        return user.role in self.allowed_roles
