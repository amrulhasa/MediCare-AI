
from rest_framework.permissions import BasePermission


class PrescriptionPermission(BasePermission):

    allowed_roles = {
        'pharmacy_owner',
        'manager',
        'pharmacist',
    }

    def has_permission(self, request, view):

        user = request.user

        # Authentication check.
        if not user.is_authenticated:
            return False

        # Platform Admin cannot access pharmacy prescriptions.
        if user.role == 'platform_admin':
            return False

        # User must belong to a pharmacy.
        if not user.pharmacy_id:
            return False

        # Only approved prescription roles are allowed.
        # DELETE is handled separately by the ViewSet destroy()
        # method, which returns HTTP 405.
        return user.role in self.allowed_roles

    def has_object_permission(self, request, view, obj):

        user = request.user

        # Strict pharmacy-level object isolation.
        if obj.pharmacy_id != user.pharmacy_id:
            return False

        # Only approved prescription roles are allowed.
        return user.role in self.allowed_roles
