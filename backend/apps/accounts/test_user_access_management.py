from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from django.contrib.auth import get_user_model
from django.contrib.auth.base_user import AbstractBaseUser
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import close_old_connections, connections
from django.test import (
    TestCase,
    TransactionTestCase,
    override_settings,
    skipUnlessDBFeature,
)
from django.urls import reverse

from rest_framework.test import APIClient

from apps.accounts.services.user_management import (
    change_managed_user_role,
    set_managed_user_active,
)


User = get_user_model()


class UserRoleAndStatusTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.owner = User.objects.create_user(
            username="owner_security",
            password="OwnerSecurity123!",
            role=User.Role.OWNER,
        )

        cls.cashier = User.objects.create_user(
            username="cashier_security",
            password="RiverMountain!7392",
            role=User.Role.CASHIER,
        )

        cls.manager = User.objects.create_user(
            username="manager_security",
            role=User.Role.MANAGER,
        )

        cls.administrator = User.objects.create_superuser(
            username="admin_security",
            password="AdminSecurity123!",
            role=User.Role.OWNER,
        )


    def change_role(self, role, **overrides):

        arguments = {
            "actor_id": self.owner.pk,
            "user_id": self.cashier.pk,
            "role": role,
        }

        arguments.update(overrides)

        return change_managed_user_role(
            **arguments,
        )


    def set_active(self, is_active, **overrides):

        arguments = {
            "actor_id": self.owner.pk,
            "user_id": self.cashier.pk,
            "is_active": is_active,
        }

        arguments.update(overrides)

        return set_managed_user_active(
            **arguments,
        )


    def login_cashier(self):

        client = APIClient()

        self.assertTrue(
            client.login(
                username=self.cashier.username,
                password="RiverMountain!7392",
            ),
        )

        self.assertEqual(
            client.get(
                reverse("accounts:me"),
            ).status_code,
            200,
        )

        return client


    def test_owner_can_change_user_role(self):

        user = self.change_role(
            User.Role.ACCOUNTANT,
        )

        user.refresh_from_db()

        self.assertEqual(
            user.role,
            User.Role.ACCOUNTANT,
        )

        self.assertEqual(
            user.session_revision,
            1,
        )


    def test_role_change_preserves_user_identity(self):

        user = self.change_role(
            User.Role.ACCOUNTANT,
        )

        self.assertEqual(
            user.pk,
            self.cashier.pk,
        )

        self.assertEqual(
            user.username,
            self.cashier.username,
        )

        self.assertEqual(
            user.password,
            self.cashier.password,
        )

        self.assertFalse(user.is_staff)

        self.assertFalse(user.is_superuser)


    def test_invalid_role_is_rejected(self):

        with self.assertRaises(ValidationError):

            self.change_role(
                "administrator",
            )

        self.cashier.refresh_from_db()

        self.assertEqual(
            self.cashier.role,
            User.Role.CASHIER,
        )

        self.assertEqual(
            self.cashier.session_revision,
            0,
        )


    def test_manager_cannot_change_roles(self):

        with self.assertRaises(PermissionDenied):

            self.change_role(
                User.Role.OWNER,
                actor_id=self.manager.pk,
            )


    def test_owner_cannot_demote_self(self):

        with self.assertRaises(PermissionDenied):

            self.change_role(
                User.Role.VIEWER,
                user_id=self.owner.pk,
            )

        self.owner.refresh_from_db()

        self.assertEqual(
            self.owner.role,
            User.Role.OWNER,
        )


    def test_administrative_role_is_protected(self):

        with self.assertRaises(PermissionDenied):

            self.change_role(
                User.Role.VIEWER,
                user_id=self.administrator.pk,
            )


    def test_unchanged_role_does_not_modify_revision(self):

        original_timestamp = self.cashier.updated_at

        user = self.change_role(
            User.Role.CASHIER,
        )

        self.assertEqual(
            user.session_revision,
            0,
        )

        self.assertEqual(
            user.updated_at,
            original_timestamp,
        )


    def test_owner_can_deactivate_user(self):

        original_count = User.objects.count()

        user = self.set_active(False)

        user.refresh_from_db()

        self.assertFalse(user.is_active)

        self.assertEqual(
            user.session_revision,
            1,
        )

        self.assertEqual(
            User.objects.count(),
            original_count,
        )


    def test_owner_can_reactivate_user(self):

        self.set_active(False)

        user = self.set_active(True)

        user.refresh_from_db()

        self.assertTrue(user.is_active)

        self.assertEqual(
            user.session_revision,
            2,
        )


    def test_owner_cannot_deactivate_self(self):

        with self.assertRaises(PermissionDenied):

            self.set_active(
                False,
                user_id=self.owner.pk,
            )

        self.owner.refresh_from_db()

        self.assertTrue(self.owner.is_active)


    def test_manager_cannot_deactivate_user(self):

        with self.assertRaises(PermissionDenied):

            self.set_active(
                False,
                actor_id=self.manager.pk,
            )


    def test_administrative_account_cannot_be_deactivated(self):

        with self.assertRaises(PermissionDenied):

            self.set_active(
                False,
                user_id=self.administrator.pk,
            )


    def test_active_status_requires_boolean(self):

        for value in (
            "false",
            "true",
            0,
            1,
            None,
        ):

            with self.subTest(value=value):

                with self.assertRaises(ValidationError):

                    self.set_active(value)


    def test_unchanged_status_does_not_modify_revision(self):

        original_timestamp = self.cashier.updated_at

        user = self.set_active(True)

        self.assertEqual(
            user.session_revision,
            0,
        )

        self.assertEqual(
            user.updated_at,
            original_timestamp,
        )


    def test_inactive_owner_cannot_manage_roles_or_status(self):

        User.objects.filter(
            pk=self.owner.pk,
        ).update(
            is_active=False,
        )

        with self.assertRaises(PermissionDenied):

            self.change_role(
                User.Role.ACCOUNTANT,
            )

        with self.assertRaises(PermissionDenied):

            self.set_active(False)


    def test_missing_target_is_rejected(self):

        with self.assertRaises(User.DoesNotExist):

            self.change_role(
                User.Role.ACCOUNTANT,
                user_id=-1,
            )

        with self.assertRaises(User.DoesNotExist):

            self.set_active(
                False,
                user_id=-1,
            )


    def test_revision_zero_preserves_existing_session_hash(self):

        expected_hash = (
            AbstractBaseUser._get_session_auth_hash(
                self.cashier,
            )
        )

        self.assertEqual(
            self.cashier.get_session_auth_hash(),
            expected_hash,
        )


    @override_settings(
        SECRET_KEY_FALLBACKS=["test-previous-secret-key"],
    )
    def test_session_hash_supports_secret_key_fallbacks(self):

        before = list(
            self.cashier.get_session_auth_fallback_hash(),
        )

        self.assertEqual(
            len(before),
            1,
        )

        user = self.change_role(
            User.Role.ACCOUNTANT,
        )

        after = list(
            user.get_session_auth_fallback_hash(),
        )

        self.assertEqual(
            len(after),
            1,
        )

        self.assertNotEqual(before, after)


    def test_role_change_invalidates_existing_session(self):

        client = self.login_cashier()

        self.change_role(
            User.Role.ACCOUNTANT,
        )

        response = client.get(
            reverse("accounts:me"),
        )

        self.assertEqual(
            response.status_code,
            403,
        )


    def test_role_change_invalidates_multiple_sessions(self):

        first_client = self.login_cashier()

        second_client = self.login_cashier()

        self.change_role(
            User.Role.ACCOUNTANT,
        )

        for client in (
            first_client,
            second_client,
        ):

            self.assertEqual(
                client.get(
                    reverse("accounts:me"),
                ).status_code,
                403,
            )


    def test_restoring_previous_role_does_not_restore_session(self):

        client = self.login_cashier()

        self.change_role(
            User.Role.ACCOUNTANT,
        )

        self.change_role(
            User.Role.CASHIER,
        )

        self.assertEqual(
            client.get(
                reverse("accounts:me"),
            ).status_code,
            403,
        )


    def test_deactivation_invalidates_session(self):

        client = self.login_cashier()

        self.set_active(False)

        self.assertEqual(
            client.get(
                reverse("accounts:me"),
            ).status_code,
            403,
        )


    def test_reactivation_does_not_restore_old_session(self):

        client = self.login_cashier()

        self.set_active(False)

        self.set_active(True)

        self.assertEqual(
            client.get(
                reverse("accounts:me"),
            ).status_code,
            403,
        )


    def test_reactivated_user_can_log_in_again(self):

        self.set_active(False)

        self.set_active(True)

        client = self.login_cashier()

        response = client.get(
            reverse("accounts:me"),
        )

        self.assertEqual(
            response.status_code,
            200,
        )


    def test_user_can_log_in_again_after_role_change(self):

        self.change_role(
            User.Role.ACCOUNTANT,
        )

        client = self.login_cashier()

        response = client.get(
            reverse("accounts:me"),
        )

        self.assertEqual(
            response.data["role"],
            User.Role.ACCOUNTANT,
        )


class ConcurrentOwnerManagementTests(TransactionTestCase):

    def setUp(self):

        self.first_owner = User.objects.create_user(
            username="concurrent_owner_1",
            role=User.Role.OWNER,
        )

        self.second_owner = User.objects.create_user(
            username="concurrent_owner_2",
            role=User.Role.OWNER,
        )


    def run_concurrent_operations(self, operation):

        barrier = Barrier(2)

        def worker(actor_id, user_id):

            close_old_connections()

            try:

                barrier.wait(timeout=10)

                operation(
                    actor_id=actor_id,
                    user_id=user_id,
                )

                return "success"

            except PermissionDenied:

                return "denied"

            finally:

                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as executor:

            first = executor.submit(
                worker,
                self.first_owner.pk,
                self.second_owner.pk,
            )

            second = executor.submit(
                worker,
                self.second_owner.pk,
                self.first_owner.pk,
            )

            results = [
                first.result(timeout=30),
                second.result(timeout=30),
            ]

        self.assertCountEqual(
            results,
            ["success", "denied"],
        )

        self.assertEqual(
            User.objects.filter(
                role=User.Role.OWNER,
                is_active=True,
            ).count(),
            1,
        )


    @skipUnlessDBFeature("has_select_for_update")
    def test_concurrent_demotions_preserve_active_owner(self):

        def operation(**arguments):

            change_managed_user_role(
                role=User.Role.VIEWER,
                **arguments,
            )

        self.run_concurrent_operations(operation)


    @skipUnlessDBFeature("has_select_for_update")
    def test_concurrent_deactivations_preserve_active_owner(self):

        def operation(**arguments):

            set_managed_user_active(
                is_active=False,
                **arguments,
            )

        self.run_concurrent_operations(operation)
