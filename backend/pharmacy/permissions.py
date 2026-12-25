
from rest_framework.permissions import BasePermission, SAFE_METHODS


class PharmacyPermission(BasePermission):

    def has_permission(self, request, view):

        user = request.user

        if not user.is_authenticated:
            return False

        # Pharmacy deletion is not allowed.
        if request.method == 'DELETE':
            return False

        # Only Platform Admin can create pharmacies
        # or access approval actions.
        if request.method == 'POST':
            return (
                user.role == 'platform_admin'
                and getattr(view, 'action', None) in {
                    'create',
                    'approve',
                    'reject',
                    'suspend',
                    'reactivate',
                }
            )
        return True

    def has_object_permission(self, request, view, obj):

        user = request.user

        # Never allow direct pharmacy deletion.
        if request.method == 'DELETE':
            return False

        # Platform Admin can view all pharmacies
        # and execute dedicated approval actions.
        if user.role == 'platform_admin':

            if request.method in SAFE_METHODS:
                return True

            return getattr(view, 'action', None) in {
                'approve',
                'reject',
                'suspend',
                'reactivate',
            }

        # Other users can access only their own pharmacy.
        if user.pharmacy_id != obj.id:
            return False

        # Associated users can read their pharmacy.
        if request.method in SAFE_METHODS:
            return True

        # Only Pharmacy Owner can update pharmacy information.
        if request.method in ['PUT', 'PATCH']:
            return user.role == 'pharmacy_owner'

        return False


class ApprovedPharmacyPermission(BasePermission):

    def has_permission(self, request, view):

        user = request.user

        if not user.is_authenticated:
            return False

        if user.role == 'platform_admin':
            return False

        if not user.pharmacy_id:
            return False

        pharmacy = user.pharmacy

        if pharmacy.status != 'approved':
            return False

        if not pharmacy.is_active:
            return False

        return True


class PlatformAdminAuditPermission(BasePermission):

    def has_permission(self, request, view):

        return (
            request.user.is_authenticated
            and request.user.role == 'platform_admin'
            and request.method in SAFE_METHODS
        )
