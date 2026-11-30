
from django.contrib.auth import get_user_model
from rest_framework.permissions import BasePermission


User = get_user_model()


class RolePermission(BasePermission):

    allowed_roles = ()

    message = "You do not have permission to perform this action."

    def has_permission(self, request, view):

        user = request.user

        if not user or not user.is_authenticated:
            return False

        if not user.is_active:
            return False

        return user.role in self.allowed_roles


class IsOwner(RolePermission):

    allowed_roles = (
        User.Role.OWNER,
    )


class IsOwnerOrManager(RolePermission):

    allowed_roles = (
        User.Role.OWNER,
        User.Role.MANAGER,
    )


class CanManageAccounting(RolePermission):

    allowed_roles = (
        User.Role.OWNER,
        User.Role.MANAGER,
        User.Role.ACCOUNTANT,
    )


class CanProcessTransactions(RolePermission):

    allowed_roles = (
        User.Role.OWNER,
        User.Role.MANAGER,
        User.Role.CASHIER,
    )


class CanViewReports(RolePermission):

    allowed_roles = (
        User.Role.OWNER,
        User.Role.MANAGER,
        User.Role.ACCOUNTANT,
    )


class IsActiveUser(BasePermission):

    def has_permission(self, request, view):

        user = request.user

        return bool(
            user
            and user.is_authenticated
            and user.is_active
        )
