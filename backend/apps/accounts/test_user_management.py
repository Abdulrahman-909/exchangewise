from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.test import TestCase

from apps.accounts.services.user_management import (
    create_managed_user,
    update_managed_user_profile,
)


User = get_user_model()


class UserManagementServiceTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.owner = User.objects.create_user(
            username="owner_test",
            password="OwnerTestPassword123!",
            role=User.Role.OWNER,
        )

        cls.manager = User.objects.create_user(
            username="manager_test",
            password="ManagerTestPassword123!",
            role=User.Role.MANAGER,
        )

        cls.cashier = User.objects.create_user(
            username="cashier_test",
            password="CashierTestPassword123!",
            role=User.Role.CASHIER,
        )

        cls.administrator = User.objects.create_superuser(
            username="admin_test",
            password="AdminTestPassword123!",
            role=User.Role.OWNER,
        )


    def create_user(self, **overrides):

        arguments = {
            "actor_id": self.owner.pk,
            "username": "managed_user",
            "password": "RiverMountain!7392",
            "role": User.Role.ACCOUNTANT,
            "first_name": " Ahmad ",
            "last_name": " Rahimi ",
            "email": "ahmad@EXAMPLE.COM",
            "phone_number": " 0700123456 ",
        }

        arguments.update(overrides)

        return create_managed_user(**arguments)


    def update_profile(self, changes, **overrides):

        arguments = {
            "actor_id": self.owner.pk,
            "user_id": self.cashier.pk,
            "changes": changes,
        }

        arguments.update(overrides)

        return update_managed_user_profile(
            **arguments,
        )


    def test_owner_can_create_user(self):

        user = self.create_user()

        self.assertIsNotNone(user.pk)

        self.assertEqual(
            user.username,
            "managed_user",
        )

        self.assertEqual(
            user.role,
            User.Role.ACCOUNTANT,
        )

        self.assertTrue(user.is_active)

        self.assertFalse(user.is_staff)

        self.assertFalse(user.is_superuser)


    def test_password_is_securely_hashed(self):

        user = self.create_user()

        self.assertNotEqual(
            user.password,
            "RiverMountain!7392",
        )

        self.assertTrue(
            user.check_password(
                "RiverMountain!7392",
            ),
        )


    def test_profile_values_are_normalized(self):

        user = self.create_user(
            username=" managed_user ",
        )

        self.assertEqual(
            user.username,
            "managed_user",
        )

        self.assertEqual(
            user.first_name,
            "Ahmad",
        )

        self.assertEqual(
            user.last_name,
            "Rahimi",
        )

        self.assertEqual(
            user.email,
            "ahmad@example.com",
        )

        self.assertEqual(
            user.phone_number,
            "0700123456",
        )


    def test_default_role_is_viewer(self):

        user = create_managed_user(
            actor_id=self.owner.pk,
            username="default_viewer",
            password="RiverMountain!7392",
        )

        self.assertEqual(
            user.role,
            User.Role.VIEWER,
        )


    def test_owner_can_assign_supported_roles(self):

        for index, role in enumerate(User.Role.values):

            with self.subTest(role=role):

                user = self.create_user(
                    username=f"managed_role_{index}",
                    role=role,
                )

                self.assertEqual(user.role, role)

                self.assertFalse(user.is_staff)

                self.assertFalse(user.is_superuser)


    def test_invalid_role_is_rejected(self):

        with self.assertRaises(ValidationError):

            self.create_user(
                role="administrator",
            )

        self.assertFalse(
            User.objects.filter(
                username="managed_user",
            ).exists(),
        )


    def test_duplicate_username_is_rejected(self):

        with self.assertRaises(ValidationError):

            self.create_user(
                username=self.cashier.username,
            )


    def test_empty_username_is_rejected(self):

        with self.assertRaises(ValidationError):

            self.create_user(
                username="   ",
            )


    def test_invalid_username_is_rejected(self):

        with self.assertRaises(ValidationError):

            self.create_user(
                username="invalid username",
            )


    def test_weak_password_is_rejected(self):

        with self.assertRaises(ValidationError) as context:

            self.create_user(
                password="123",
            )

        self.assertIn(
            "password",
            context.exception.message_dict,
        )

        self.assertFalse(
            User.objects.filter(
                username="managed_user",
            ).exists(),
        )


    def test_invalid_password_values_are_rejected(self):

        for password in (
            "",
            None,
            12345678,
            "x" * 257,
        ):

            with self.subTest(password_type=type(password)):

                with self.assertRaises(ValidationError):

                    self.create_user(
                        password=password,
                    )


    def test_invalid_email_is_rejected(self):

        with self.assertRaises(ValidationError):

            self.create_user(
                email="invalid-email",
            )


    def test_overlong_phone_number_is_rejected(self):

        with self.assertRaises(ValidationError):

            self.create_user(
                phone_number="1" * 31,
            )


    def test_non_owner_roles_cannot_register_users(self):

        for index, role in enumerate((
            User.Role.MANAGER,
            User.Role.ACCOUNTANT,
            User.Role.CASHIER,
            User.Role.VIEWER,
        )):

            with self.subTest(role=role):

                actor = User.objects.create_user(
                    username=f"unauthorized_{index}",
                    role=role,
                )

                with self.assertRaises(PermissionDenied):

                    self.create_user(
                        actor_id=actor.pk,
                    )


    def test_inactive_owner_cannot_register_users(self):

        User.objects.filter(
            pk=self.owner.pk,
        ).update(
            is_active=False,
        )

        with self.assertRaises(PermissionDenied):

            self.create_user()


    def test_missing_actor_is_rejected(self):

        with self.assertRaises(PermissionDenied):

            self.create_user(
                actor_id=-1,
            )


    def test_superuser_without_owner_role_is_rejected(self):

        User.objects.filter(
            pk=self.administrator.pk,
        ).update(
            role=User.Role.VIEWER,
        )

        with self.assertRaises(PermissionDenied):

            self.create_user(
                actor_id=self.administrator.pk,
            )


    def test_owner_can_update_user_profile(self):

        original_password = self.cashier.password

        user = self.update_profile({
            "first_name": " Ali ",
            "last_name": " Ahmadi ",
            "email": "ali@EXAMPLE.COM",
            "phone_number": " 0790123456 ",
        })

        user.refresh_from_db()

        self.assertEqual(
            user.first_name,
            "Ali",
        )

        self.assertEqual(
            user.last_name,
            "Ahmadi",
        )

        self.assertEqual(
            user.email,
            "ali@example.com",
        )

        self.assertEqual(
            user.phone_number,
            "0790123456",
        )

        self.assertEqual(
            user.username,
            self.cashier.username,
        )

        self.assertEqual(
            user.role,
            User.Role.CASHIER,
        )

        self.assertEqual(
            user.password,
            original_password,
        )


    def test_partial_profile_update_preserves_other_fields(self):

        user = self.update_profile({
            "first_name": "Ahmad",
        })

        self.assertEqual(
            user.first_name,
            "Ahmad",
        )

        self.assertEqual(
            user.last_name,
            self.cashier.last_name,
        )

        self.assertEqual(
            user.email,
            self.cashier.email,
        )


    def test_profile_update_rejects_protected_fields(self):

        protected_fields = {
            "username": "new_username",
            "role": User.Role.OWNER,
            "is_active": False,
            "is_staff": True,
            "is_superuser": True,
            "password": "UnauthorizedPassword!",
            "groups": [1],
            "user_permissions": [1],
        }

        for field, value in protected_fields.items():

            with self.subTest(field=field):

                with self.assertRaises(ValidationError):

                    self.update_profile({
                        field: value,
                    })


    def test_manager_cannot_update_user_profile(self):

        with self.assertRaises(PermissionDenied):

            self.update_profile(
                {"first_name": "Unauthorized"},
                actor_id=self.manager.pk,
            )


    def test_administrative_accounts_are_protected(self):

        with self.assertRaises(PermissionDenied):

            self.update_profile(
                {"first_name": "Unauthorized"},
                user_id=self.administrator.pk,
            )


    def test_staff_accounts_are_protected(self):

        User.objects.filter(
            pk=self.cashier.pk,
        ).update(is_staff=True)

        with self.assertRaises(PermissionDenied):

            self.update_profile({
                "first_name": "Unauthorized",
            })


    def test_missing_target_is_rejected(self):

        with self.assertRaises(User.DoesNotExist):

            self.update_profile(
                {"first_name": "Unknown"},
                user_id=-1,
            )


    def test_invalid_profile_update_rolls_back(self):

        original_first_name = self.cashier.first_name

        with self.assertRaises(ValidationError):

            self.update_profile({
                "first_name": "Changed",
                "email": "invalid-email",
            })

        self.cashier.refresh_from_db()

        self.assertEqual(
            self.cashier.first_name,
            original_first_name,
        )


    def test_profile_fields_must_be_strings(self):

        with self.assertRaises(ValidationError):

            self.update_profile({
                "first_name": 123,
            })


    def test_empty_profile_update_does_not_modify_timestamp(self):

        original_timestamp = self.cashier.updated_at

        user = self.update_profile({})

        user.refresh_from_db()

        self.assertEqual(
            user.updated_at,
            original_timestamp,
        )
