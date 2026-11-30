
from types import SimpleNamespace

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.test import SimpleTestCase

from .permissions import (
    RolePermission,
    IsOwner,
    IsOwnerOrManager,
    CanManageAccounting,
    CanProcessTransactions,
    CanViewReports,
    IsActiveUser,
)


User = get_user_model()


class RolePermissionTests(SimpleTestCase):

    def check_permission(
        self,
        permission_class,
        role,
        is_active=True,
    ):
        user = User(
            username="testuser",
            role=role,
            is_active=is_active,
        )

        request = SimpleNamespace(user=user)

        return permission_class().has_permission(
            request,
            None,
        )

    def assert_allowed_roles(
        self,
        permission_class,
        allowed_roles,
    ):
        for role in User.Role.values:

            with self.subTest(
                permission=permission_class.__name__,
                role=role,
            ):
                result = self.check_permission(
                    permission_class,
                    role,
                )

                self.assertEqual(
                    result,
                    role in allowed_roles,
                )

    def test_owner_permission(self):
        self.assert_allowed_roles(
            IsOwner,
            [User.Role.OWNER],
        )

    def test_owner_or_manager_permission(self):
        self.assert_allowed_roles(
            IsOwnerOrManager,
            [
                User.Role.OWNER,
                User.Role.MANAGER,
            ],
        )

    def test_accounting_permission(self):
        self.assert_allowed_roles(
            CanManageAccounting,
            [
                User.Role.OWNER,
                User.Role.MANAGER,
                User.Role.ACCOUNTANT,
            ],
        )

    def test_transaction_permission(self):
        self.assert_allowed_roles(
            CanProcessTransactions,
            [
                User.Role.OWNER,
                User.Role.MANAGER,
                User.Role.CASHIER,
            ],
        )

    def test_report_permission(self):
        self.assert_allowed_roles(
            CanViewReports,
            [
                User.Role.OWNER,
                User.Role.MANAGER,
                User.Role.ACCOUNTANT,
            ],
        )

    def test_active_user_permission(self):
        self.assert_allowed_roles(
            IsActiveUser,
            User.Role.values,
        )

    def test_anonymous_user_is_rejected(self):
        request = SimpleNamespace(
            user=AnonymousUser(),
        )

        permissions = [
            RolePermission,
            IsOwner,
            IsOwnerOrManager,
            CanManageAccounting,
            CanProcessTransactions,
            CanViewReports,
            IsActiveUser,
        ]

        for permission in permissions:
            with self.subTest(
                permission=permission.__name__,
            ):
                self.assertFalse(
                    permission().has_permission(
                        request,
                        None,
                    )
                )

    def test_inactive_users_are_rejected(self):
        permissions = [
            IsOwner,
            IsOwnerOrManager,
            CanManageAccounting,
            CanProcessTransactions,
            CanViewReports,
            IsActiveUser,
        ]

        for permission in permissions:
            for role in User.Role.values:

                with self.subTest(
                    permission=permission.__name__,
                    role=role,
                ):
                    self.assertFalse(
                        self.check_permission(
                            permission,
                            role,
                            is_active=False,
                        )
                    )

    def test_base_permission_denies_by_default(self):
        self.assert_allowed_roles(
            RolePermission,
            [],
        )

    def test_unknown_role_is_rejected(self):
        self.assertFalse(
            self.check_permission(
                CanProcessTransactions,
                "unknown_role",
            )
        )

    def test_superuser_does_not_bypass_role(self):
        user = User(
            username="testsuperuser",
            role=User.Role.VIEWER,
            is_active=True,
            is_superuser=True,
        )

        request = SimpleNamespace(user=user)

        self.assertFalse(
            IsOwner().has_permission(request, None)
        )
