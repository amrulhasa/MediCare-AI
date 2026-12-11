
from rest_framework.permissions import BasePermission, SAFE_METHODS


class CustomerPermission(BasePermission):

    allowed_roles = [
        'pharmacy_owner',
        'manager',
        'pharmacist',
        'cashier',
    ]

    write_roles = [
        'pharmacy_owner',
        'manager',
        'cashier',
    ]

    archive_roles = [
        'pharmacy_owner',
        'manager',
    ]

    def has_permission(self, request, view):

        user = request.user

        if not user.is_authenticated:
            return False

        if user.role == 'platform_admin':
            return False

        if not user.pharmacy_id:
            return False

        if request.method in SAFE_METHODS:
            return user.role in self.allowed_roles

        if request.method == 'DELETE':
            return False

        if getattr(view, 'action', None) in ['archive', 'restore']:
            return user.role in self.archive_roles

        return user.role in self.write_roles

    def has_object_permission(self, request, view, obj):

        user = request.user

        if user.pharmacy_id != obj.pharmacy_id:
            return False

        if request.method in SAFE_METHODS:
            return user.role in self.allowed_roles

        if request.method == 'DELETE':
            return False

        if getattr(view, 'action', None) in ['archive', 'restore']:
            return user.role in self.archive_roles

        return user.role in self.write_roles
