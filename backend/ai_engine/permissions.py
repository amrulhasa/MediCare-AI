
from rest_framework.permissions import BasePermission

from pharmacy.permissions import ApprovedPharmacyPermission


AI_FEATURE_ROLES = {
    'demand_prediction': {
        'pharmacy_owner',
        'manager',
        'inventory_manager',
    },
    'forecast_history': {
        'pharmacy_owner',
        'manager',
        'inventory_manager',
    },
    'expiry_risk': {
        'pharmacy_owner',
        'manager',
        'pharmacist',
        'inventory_manager',
    },
    'slow_moving': {
        'pharmacy_owner',
        'manager',
        'inventory_manager',
    },
    'overstock': {
        'pharmacy_owner',
        'manager',
        'inventory_manager',
    },
    'low_stock_risk': {
        'pharmacy_owner',
        'manager',
        'pharmacist',
        'inventory_manager',
    },
    'business_assistant': {
        'pharmacy_owner',
        'manager',
    },
}


class AIPermission(BasePermission):
    """
    Controls access to AI features based on pharmacy staff roles.

    All AI features require:
    - Authentication
    - An approved and active pharmacy
    - An explicitly authorized role
    - A valid AI feature identifier on the view
    """

    message = 'You do not have permission to access this AI feature.'

    def has_permission(self, request, view):

        user = request.user

        if not user or not user.is_authenticated:
            return False

        # Platform Admin must never access pharmacy AI data.
        if user.role == 'platform_admin':
            return False

        # Reuse the existing approved pharmacy security policy.
        approved_permission = ApprovedPharmacyPermission()

        if not approved_permission.has_permission(request, view):
            return False

        # Every AI view must explicitly declare its feature.
        ai_feature = getattr(view, 'ai_feature', None)

        if ai_feature not in AI_FEATURE_ROLES:
            return False

        allowed_roles = AI_FEATURE_ROLES[ai_feature]

        return user.role in allowed_roles
