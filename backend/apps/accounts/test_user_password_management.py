from django.contrib.auth import authenticate, get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.test import TestCase
from django.urls import reverse

from rest_framework.test import APIClient

from apps.accounts.services.user_management import (
    reset_managed_user_password,
    change_own_password,
)


User = get_user_model()


class UserPasswordManagementTests(TestCase):

    original_password = "RiverMountain!7392"

    new_password = "OceanForest!8642"


    @classmethod
    def setUpTestData(cls):

        cls.owner = User.objects.create_user(
            username="password_owner",
            password="OwnerSecurity123!",
            role=User.Role.OWNER,
        )

        cls.cashier = User.objects.create_user(
            username="password_cashier",
            password=cls.original_password,
            role=User.Role.CASHIER,
        )

        cls.manager = User.objects.create_user(
            username="password_manager",
            role=User.Role.MANAGER,
        )

        cls.administrator = User.objects.create_superuser(
            username="password_admin",
            password=cls.original_password,
            role=User.Role.OWNER,
        )


    def reset_password(self, **overrides):

        arguments = {
            "actor_id": self.owner.pk,
            "user_id": self.cashier.pk,
            "new_password": self.new_password,
        }

        arguments.update(overrides)

        return reset_managed_user_password(
            **arguments,
        )


    def change_password(self, **overrides):

        arguments = {
            "actor_id": self.cashier.pk,
            "current_password": self.original_password,
            "new_password": self.new_password,
        }

        arguments.update(overrides)

        return change_own_password(
            **arguments,
        )


    def authenticated_client(self):

        client = APIClient()

        self.assertTrue(
            client.login(
                username=self.cashier.username,
                password=self.original_password,
            ),
        )

        self.assertEqual(
            client.get(
                reverse("accounts:me"),
            ).status_code,
            200,
        )

        return client


    def assert_password_unchanged(self):

        self.cashier.refresh_from_db()

        self.assertTrue(
            self.cashier.check_password(
                self.original_password,
            ),
        )

        self.assertEqual(
            self.cashier.session_revision,
            0,
        )


    def test_owner_can_reset_password(self):

        user = self.reset_password()

        user.refresh_from_db()

        self.assertTrue(
            user.check_password(
                self.new_password,
            ),
        )

        self.assertFalse(
            user.check_password(
                self.original_password,
            ),
        )

        self.assertEqual(
            user.session_revision,
            1,
        )


    def test_reset_password_is_hashed(self):

        user = self.reset_password()

        self.assertNotEqual(
            user.password,
            self.new_password,
        )


    def test_reset_preserves_user_identity_and_role(self):

        user = self.reset_password()

        self.assertEqual(
            user.pk,
            self.cashier.pk,
        )

        self.assertEqual(
            user.username,
            self.cashier.username,
        )

        self.assertEqual(
            user.role,
            User.Role.CASHIER,
        )

        self.assertTrue(user.is_active)

        self.assertFalse(user.is_staff)

        self.assertFalse(user.is_superuser)


    def test_non_owner_roles_cannot_reset_password(self):

        for index, role in enumerate((
            User.Role.MANAGER,
            User.Role.ACCOUNTANT,
            User.Role.CASHIER,
            User.Role.VIEWER,
        )):

            with self.subTest(role=role):

                actor = User.objects.create_user(
                    username=f"password_actor_{index}",
                    role=role,
                )

                with self.assertRaises(PermissionDenied):

                    self.reset_password(
                        actor_id=actor.pk,
                    )

        self.assert_password_unchanged()


    def test_inactive_owner_cannot_reset_password(self):

        User.objects.filter(
            pk=self.owner.pk,
        ).update(
            is_active=False,
        )

        with self.assertRaises(PermissionDenied):

            self.reset_password()

        self.assert_password_unchanged()


    def test_owner_cannot_reset_own_password(self):

        with self.assertRaises(PermissionDenied):

            self.reset_password(
                user_id=self.owner.pk,
            )


    def test_administrative_password_is_protected(self):

        with self.assertRaises(PermissionDenied):

            self.reset_password(
                user_id=self.administrator.pk,
            )


    def test_staff_password_is_protected(self):

        User.objects.filter(
            pk=self.cashier.pk,
        ).update(
            is_staff=True,
        )

        with self.assertRaises(PermissionDenied):

            self.reset_password()

        self.assert_password_unchanged()


    def test_missing_reset_target_is_rejected(self):

        with self.assertRaises(User.DoesNotExist):

            self.reset_password(
                user_id=-1,
            )


    def test_reset_rejects_weak_password(self):

        with self.assertRaises(ValidationError):

            self.reset_password(
                new_password="123",
            )

        self.assert_password_unchanged()


    def test_reset_rejects_previous_password(self):

        with self.assertRaises(ValidationError):

            self.reset_password(
                new_password=self.original_password,
            )

        self.assert_password_unchanged()


    def test_reset_preserves_inactive_status(self):

        User.objects.filter(
            pk=self.cashier.pk,
        ).update(
            is_active=False,
        )

        user = self.reset_password()

        user.refresh_from_db()

        self.assertFalse(user.is_active)

        self.assertTrue(
            user.check_password(
                self.new_password,
            ),
        )


    def test_reset_invalidates_all_existing_sessions(self):

        first_client = self.authenticated_client()

        second_client = self.authenticated_client()

        self.reset_password()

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


    def test_old_password_cannot_authenticate_after_reset(self):

        self.reset_password()

        self.assertIsNone(
            authenticate(
                username=self.cashier.username,
                password=self.original_password,
            ),
        )


    def test_new_password_can_authenticate_after_reset(self):

        self.reset_password()

        self.assertIsNotNone(
            authenticate(
                username=self.cashier.username,
                password=self.new_password,
            ),
        )


    def test_active_user_can_change_own_password(self):

        user = self.change_password()

        user.refresh_from_db()

        self.assertTrue(
            user.check_password(
                self.new_password,
            ),
        )

        self.assertEqual(
            user.session_revision,
            1,
        )


    def test_incorrect_current_password_is_rejected(self):

        with self.assertRaises(ValidationError) as context:

            self.change_password(
                current_password="IncorrectPassword!",
            )

        self.assertIn(
            "current_password",
            context.exception.message_dict,
        )

        self.assert_password_unchanged()


    def test_invalid_current_password_values_are_rejected(self):

        for current_password in (
            "",
            None,
            123,
            "x" * 4097,
        ):

            with self.subTest(
                password_type=type(current_password),
            ):

                with self.assertRaises(ValidationError):

                    self.change_password(
                        current_password=current_password,
                    )

        self.assert_password_unchanged()


    def test_inactive_user_cannot_change_password(self):

        User.objects.filter(
            pk=self.cashier.pk,
        ).update(
            is_active=False,
        )

        with self.assertRaises(PermissionDenied):

            self.change_password()

        self.assert_password_unchanged()


    def test_missing_user_cannot_change_password(self):

        with self.assertRaises(PermissionDenied):

            self.change_password(
                actor_id=-1,
            )


    def test_own_password_change_rejects_weak_password(self):

        with self.assertRaises(ValidationError):

            self.change_password(
                new_password="123",
            )

        self.assert_password_unchanged()


    def test_own_password_change_rejects_password_reuse(self):

        with self.assertRaises(ValidationError):

            self.change_password(
                new_password=self.original_password,
            )

        self.assert_password_unchanged()


    def test_password_whitespace_is_preserved(self):

        password = "  ForestOcean!5731  "

        user = self.change_password(
            new_password=password,
        )

        self.assertTrue(
            user.check_password(password),
        )

        self.assertFalse(
            user.check_password(
                password.strip(),
            ),
        )


    def test_administrator_can_change_own_password(self):

        user = self.change_password(
            actor_id=self.administrator.pk,
        )

        self.assertTrue(user.is_staff)

        self.assertTrue(user.is_superuser)

        self.assertTrue(
            user.check_password(
                self.new_password,
            ),
        )


    def test_own_password_change_invalidates_existing_sessions(self):

        first_client = self.authenticated_client()

        second_client = self.authenticated_client()

        self.change_password()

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


    def test_failed_password_change_preserves_existing_session(self):

        client = self.authenticated_client()

        with self.assertRaises(ValidationError):

            self.change_password(
                current_password="IncorrectPassword!",
            )

        self.assertEqual(
            client.get(
                reverse("accounts:me"),
            ).status_code,
            200,
        )
