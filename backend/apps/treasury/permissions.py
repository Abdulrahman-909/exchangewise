from rest_framework.permissions import BasePermission, SAFE_METHODS

from apps.accounts.models import User


MANAGEMENT_ROLES = (
    User.Role.OWNER,
    User.Role.MANAGER,
)

OPERATION_ROLES = (
    *MANAGEMENT_ROLES,
    User.Role.CASHIER,
)

VIEW_ROLES = (
    *OPERATION_ROLES,
    User.Role.ACCOUNTANT,
)


def has_treasury_role(user, roles):

    return bool(
        user
        and user.is_authenticated
        and user.is_active
        and user.role in roles
    )


class CanViewTreasury(BasePermission):

    message = "You do not have permission to view treasury."

    def has_permission(self, request, view):

        return (
            request.method in SAFE_METHODS
            and has_treasury_role(
                request.user,
                VIEW_ROLES,
            )
        )


class CanManageTreasury(BasePermission):

    message = "Treasury management permission is required."

    def has_permission(self, request, view):

        if request.method in SAFE_METHODS:

            return has_treasury_role(
                request.user,
                VIEW_ROLES,
            )

        if request.method in ("POST", "PATCH"):

            return has_treasury_role(
                request.user,
                MANAGEMENT_ROLES,
            )

        return False


class CanOperateTreasury(BasePermission):

    message = "Treasury operation permission is required."

    def has_permission(self, request, view):

        if request.method in SAFE_METHODS:

            return has_treasury_role(
                request.user,
                VIEW_ROLES,
            )

        if request.method == "POST":

            return has_treasury_role(
                request.user,
                OPERATION_ROLES,
            )

        return False


class CanMoveTreasuryCash(BasePermission):

    message = "Cash movement requires management permission."

    def has_permission(self, request, view):

        return (
            request.method == "POST"
            and has_treasury_role(
                request.user,
                MANAGEMENT_ROLES,
            )
        )
