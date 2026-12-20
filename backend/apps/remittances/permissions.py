from rest_framework.permissions import BasePermission, SAFE_METHODS

from apps.treasury.permissions import (
    MANAGEMENT_ROLES,
    VIEW_ROLES,
    has_treasury_role,
)


class CanViewRemittances(BasePermission):

    message = "Remittance viewing permission is required."

    def has_permission(self, request, view):

        return (
            request.method in SAFE_METHODS
            and has_treasury_role(
                request.user,
                VIEW_ROLES,
            )
        )


class CanManageRemittances(BasePermission):

    message = "Remittance management permission is required."

    def has_permission(self, request, view):

        if request.method in SAFE_METHODS:

            return has_treasury_role(
                request.user,
                VIEW_ROLES,
            )

        if request.method == "POST":

            return has_treasury_role(
                request.user,
                MANAGEMENT_ROLES,
            )

        return False
