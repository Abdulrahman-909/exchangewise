
from types import SimpleNamespace

from django.contrib.auth.models import AnonymousUser
from django.test import SimpleTestCase

from apps.accounts.models import User

from .permissions import (
    CanViewCurrencies,
    ExchangeRatePermission,
)


class CurrencyPermissionTests(SimpleTestCase):

    roles = (
        User.Role.OWNER,
        User.Role.MANAGER,
        User.Role.ACCOUNTANT,
        User.Role.CASHIER,
        User.Role.VIEWER,
    )

    allowed_read_roles = (
        User.Role.OWNER,
        User.Role.MANAGER,
        User.Role.ACCOUNTANT,
        User.Role.CASHIER,
    )

    def make_request(
        self,
        role,
        method="GET",
        is_active=True,
        is_superuser=False,
    ):

        user = User(
            username="permission_test",
            role=role,
            is_active=is_active,
            is_superuser=is_superuser,
        )

        return SimpleNamespace(
            user=user,
            method=method,
        )

    def test_currency_read_permissions(self):

        permission = CanViewCurrencies()

        for role in self.roles:

            with self.subTest(role=role):

                request = self.make_request(role)

                self.assertEqual(
                    permission.has_permission(request, None),
                    role in self.allowed_read_roles,
                )

    def test_currency_safe_methods(self):

        permission = CanViewCurrencies()

        for role in self.roles:

            for method in ("GET", "HEAD", "OPTIONS"):

                with self.subTest(role=role, method=method):

                    request = self.make_request(role, method)

                    self.assertEqual(
                        permission.has_permission(request, None),
                        role in self.allowed_read_roles,
                    )

    def test_currency_write_methods_denied(self):

        permission = CanViewCurrencies()

        for role in self.roles:

            for method in ("POST", "PUT", "PATCH", "DELETE"):

                with self.subTest(role=role, method=method):

                    request = self.make_request(role, method)

                    self.assertFalse(
                        permission.has_permission(request, None)
                    )

    def test_anonymous_currency_access_denied(self):

        request = SimpleNamespace(
            user=AnonymousUser(),
            method="GET",
        )

        self.assertFalse(
            CanViewCurrencies().has_permission(request, None)
        )

    def test_inactive_currency_users_denied(self):

        for role in self.roles:

            with self.subTest(role=role):

                request = self.make_request(
                    role,
                    is_active=False,
                )

                self.assertFalse(
                    CanViewCurrencies().has_permission(
                        request,
                        None,
                    )
                )

    def test_unknown_currency_role_denied(self):

        request = self.make_request("unknown")

        self.assertFalse(
            CanViewCurrencies().has_permission(request, None)
        )

    def test_missing_currency_user_denied(self):

        request = SimpleNamespace(
            user=None,
            method="GET",
        )

        self.assertFalse(
            CanViewCurrencies().has_permission(request, None)
        )


class ExchangeRatePermissionTests(SimpleTestCase):

    roles = (
        User.Role.OWNER,
        User.Role.MANAGER,
        User.Role.ACCOUNTANT,
        User.Role.CASHIER,
        User.Role.VIEWER,
    )

    allowed_read_roles = (
        User.Role.OWNER,
        User.Role.MANAGER,
        User.Role.ACCOUNTANT,
        User.Role.CASHIER,
    )

    allowed_write_roles = (
        User.Role.OWNER,
        User.Role.MANAGER,
    )

    def make_request(
        self,
        role,
        method="GET",
        is_active=True,
        is_superuser=False,
    ):

        user = User(
            username="rate_permission_test",
            role=role,
            is_active=is_active,
            is_superuser=is_superuser,
        )

        return SimpleNamespace(
            user=user,
            method=method,
        )

    def test_rate_read_permissions(self):

        permission = ExchangeRatePermission()

        for role in self.roles:

            for method in ("GET", "HEAD", "OPTIONS"):

                with self.subTest(role=role, method=method):

                    request = self.make_request(role, method)

                    self.assertEqual(
                        permission.has_permission(request, None),
                        role in self.allowed_read_roles,
                    )

    def test_rate_creation_permissions(self):

        permission = ExchangeRatePermission()

        for role in self.roles:

            with self.subTest(role=role):

                request = self.make_request(role, "POST")

                self.assertEqual(
                    permission.has_permission(request, None),
                    role in self.allowed_write_roles,
                )

    def test_rate_update_denied_for_all_roles(self):

        permission = ExchangeRatePermission()

        for role in self.roles:

            for method in ("PUT", "PATCH"):

                with self.subTest(role=role, method=method):

                    request = self.make_request(role, method)

                    self.assertFalse(
                        permission.has_permission(request, None)
                    )

    def test_rate_deletion_denied_for_all_roles(self):

        permission = ExchangeRatePermission()

        for role in self.roles:

            with self.subTest(role=role):

                request = self.make_request(role, "DELETE")

                self.assertFalse(
                    permission.has_permission(request, None)
                )

    def test_anonymous_rate_access_denied(self):

        permission = ExchangeRatePermission()

        for method in ("GET", "POST", "PUT", "PATCH", "DELETE"):

            with self.subTest(method=method):

                request = SimpleNamespace(
                    user=AnonymousUser(),
                    method=method,
                )

                self.assertFalse(
                    permission.has_permission(request, None)
                )

    def test_inactive_rate_users_denied(self):

        permission = ExchangeRatePermission()

        for role in self.roles:

            for method in ("GET", "POST"):

                with self.subTest(role=role, method=method):

                    request = self.make_request(
                        role,
                        method,
                        is_active=False,
                    )

                    self.assertFalse(
                        permission.has_permission(request, None)
                    )

    def test_unknown_rate_role_denied(self):

        permission = ExchangeRatePermission()

        for method in ("GET", "POST"):

            with self.subTest(method=method):

                request = self.make_request("unknown", method)

                self.assertFalse(
                    permission.has_permission(request, None)
                )

    def test_missing_rate_user_denied(self):

        request = SimpleNamespace(
            user=None,
            method="GET",
        )

        self.assertFalse(
            ExchangeRatePermission().has_permission(
                request,
                None,
            )
        )

    def test_superuser_cannot_bypass_role_permissions(self):

        request = self.make_request(
            User.Role.VIEWER,
            method="POST",
            is_superuser=True,
        )

        self.assertFalse(
            ExchangeRatePermission().has_permission(
                request,
                None,
            )
        )

    def test_owner_cannot_delete_historical_rates(self):

        request = self.make_request(
            User.Role.OWNER,
            method="DELETE",
        )

        self.assertFalse(
            ExchangeRatePermission().has_permission(
                request,
                None,
            )
        )
