
from rest_framework.permissions import BasePermission, SAFE_METHODS

from pharmacy.permissions import ApprovedPharmacyPermission


class ReportPermission(BasePermission):

    report_roles = {
        'monthly_sales': [
            'pharmacy_owner',
            'manager',
            'pharmacist',
            'cashier',
            'accountant',
        ],

                'daily_sales': [
            'pharmacy_owner',
            'manager',
            'pharmacist',
            'cashier',
            'accountant',
        ],

        'sales_trend': [
            'pharmacy_owner',
            'manager',
            'pharmacist',
            'cashier',
            'accountant',
        ],

        'top_selling': [
            'pharmacy_owner',
            'manager',
            'pharmacist',
            'cashier',
            'accountant',
        ],

        'stock': [
            'pharmacy_owner',
            'manager',
            'pharmacist',
            'inventory_manager',
        ],

        'purchase': [
            'pharmacy_owner',
            'manager',
            'inventory_manager',
            'accountant',
        ],

        'profit': [
            'pharmacy_owner',
            'manager',
            'accountant',
        ],
    }

    def has_permission(self, request, view):

        user = request.user

        if not user or not user.is_authenticated:
            return False

        if request.method not in SAFE_METHODS:
            return False

        if user.role == 'platform_admin':
            return False

        if not user.pharmacy_id:
            return False

        report_type = getattr(view, 'report_type', None)

        allowed_roles = self.report_roles.get(report_type, [])

        if user.role not in allowed_roles:
            return False

        return ApprovedPharmacyPermission().has_permission(
            request,
            view,
        )
