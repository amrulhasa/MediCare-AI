
from rest_framework.permissions import BasePermission, SAFE_METHODS


class MedicinePermission(BasePermission):

    allowed_roles = [
        'pharmacy_owner',
        'manager',
        'inventory_manager',
    ]

    def has_permission(self, request, view):
        user = request.user

        if not user.is_authenticated:
            return False

        if user.role == 'platform_admin' or not user.pharmacy_id:
            return False

        if request.method in SAFE_METHODS:
            return True

        if request.method == 'DELETE':
            return False

        return user.role in self.allowed_roles

    def has_object_permission(self, request, view, obj):
        user = request.user

        if user.pharmacy_id != obj.pharmacy_id:
            return False

        if request.method in SAFE_METHODS:
            return True

        if request.method == 'DELETE':
            return False

        return user.role in self.allowed_roles


class MedicineBatchPermission(BasePermission):

    allowed_roles = [
        'pharmacy_owner',
        'manager',
        'inventory_manager',
    ]

    def has_permission(self, request, view):
        user = request.user

        if not user.is_authenticated:
            return False

        if user.role == 'platform_admin' or not user.pharmacy_id:
            return False

        if request.method in SAFE_METHODS:
            return True

        if request.method == 'DELETE':
            return False

        return user.role in self.allowed_roles

    def has_object_permission(self, request, view, obj):
        user = request.user

        if obj.medicine.pharmacy_id != user.pharmacy_id:
            return False

        if request.method in SAFE_METHODS:
            return True

        if request.method == 'DELETE':
            return False

        return user.role in self.allowed_roles
