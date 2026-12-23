from rest_framework.permissions import (
    BasePermission,
    SAFE_METHODS,
)


VIEW_ROLES = {
    "owner",
    "manager",
    "accountant",
}


MANAGEMENT_ROLES = {
    "owner",
    "manager",
}


class CanViewExpenses(BasePermission):

    def has_permission(self, request, view):

        user = request.user

        return (
            user.is_authenticated
            and user.is_active
            and user.role in VIEW_ROLES
            and request.method in SAFE_METHODS
        )


class CanManageExpenses(BasePermission):

    def has_permission(self, request, view):

        user = request.user

        if not user.is_authenticated or not user.is_active:

            return False

        if request.method in SAFE_METHODS:

            return user.role in VIEW_ROLES

        if request.method in {"POST", "PATCH"}:

            return user.role in MANAGEMENT_ROLES

        return False
