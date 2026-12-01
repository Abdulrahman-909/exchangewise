
from rest_framework.permissions import BasePermission, SAFE_METHODS

from apps.accounts.models import User


class CanViewCurrencies(BasePermission):

    message = "You do not have permission to view currencies."

    def has_permission(self, request, view):

        user = request.user

        return bool(
            user
            and user.is_authenticated
            and user.is_active
            and request.method in SAFE_METHODS
            and user.role in (
                User.Role.OWNER,
                User.Role.MANAGER,
                User.Role.ACCOUNTANT,
                User.Role.CASHIER,
            )
        )


class ExchangeRatePermission(BasePermission):

    message = "You do not have permission to perform this action."

    def has_permission(self, request, view):

        user = request.user

        if not user or not user.is_authenticated:
            return False

        if not user.is_active:
            return False

        if request.method in SAFE_METHODS:

            return user.role in (
                User.Role.OWNER,
                User.Role.MANAGER,
                User.Role.ACCOUNTANT,
                User.Role.CASHIER,
            )

        if request.method == "POST":

            return user.role in (
                User.Role.OWNER,
                User.Role.MANAGER,
            )

        return False
