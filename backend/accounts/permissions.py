
from rest_framework.permissions import BasePermission


class IsPharmacyOwner(BasePermission):
    """
    Allows access only to authenticated pharmacy owners.
    """

    message = "Only pharmacy owners are allowed to perform this action."

    def has_permission(self, request, view):

        user = request.user

        return bool(
            user
            and user.is_authenticated
            and user.role == "pharmacy_owner"
            and user.pharmacy_id is not None
        )
