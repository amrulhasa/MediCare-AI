
from rest_framework.permissions import BasePermission, SAFE_METHODS


class SalePermission(BasePermission):

    # Roles allowed to view sales and reports
    view_roles = [
        'pharmacy_owner',
        'manager',
        'pharmacist',
        'cashier',
        'accountant',
    ]

    # Roles allowed to create sales
    create_roles = [
        'pharmacy_owner',
        'manager',
        'pharmacist',
        'cashier',
    ]

    def has_permission(self, request, view):

        user = request.user

        if not user or not user.is_authenticated:
            return False

        # Platform Admin cannot access pharmacy sales
        if user.role == 'platform_admin':
            return False

        # User must belong to a pharmacy
        if not user.pharmacy_id:
            return False

        # GET, HEAD, OPTIONS
        if request.method in SAFE_METHODS:
            return user.role in self.view_roles

        # Only approved operational roles can create sales
        if request.method == 'POST':
            return user.role in self.create_roles

        # PUT, PATCH, DELETE and other methods are blocked
        return False

    def has_object_permission(self, request, view, obj):

        user = request.user

        if not user or not user.is_authenticated:
            return False

        if user.role == 'platform_admin':
            return False

        if not user.pharmacy_id:
            return False

        # Prevent access to another pharmacy's sale
        if user.pharmacy_id != obj.pharmacy_id:
            return False

        # Object-level read access
        if request.method in SAFE_METHODS:
            return user.role in self.view_roles

        # No direct object update or deletion
        return False
