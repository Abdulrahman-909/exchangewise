
from django.contrib.auth import authenticate, get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase


User = get_user_model()


class UserModelTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="testuser",
            password="TestPassword123!",
            first_name="Test",
            last_name="User",
        )

    def test_create_user(self):
        self.assertEqual(self.user.username, "testuser")
        self.assertTrue(self.user.is_active)
        self.assertFalse(self.user.is_staff)
        self.assertFalse(self.user.is_superuser)

    def test_password_is_hashed(self):
        self.assertNotEqual(
            self.user.password,
            "TestPassword123!",
        )

        self.assertTrue(
            self.user.check_password("TestPassword123!")
        )

    def test_default_user_role(self):
        self.assertEqual(
            self.user.role,
            User.Role.VIEWER,
        )

    def test_create_superuser(self):
        admin = User.objects.create_superuser(
            username="testadmin",
            password="AdminPassword123!",
            role=User.Role.OWNER,
        )

        self.assertTrue(admin.is_staff)
        self.assertTrue(admin.is_superuser)
        self.assertEqual(admin.role, User.Role.OWNER)

    def test_username_is_unique(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                User.objects.create_user(
                    username="testuser",
                    password="AnotherPassword123!",
                )

    def test_authentication_with_valid_credentials(self):
        user = authenticate(
            username="testuser",
            password="TestPassword123!",
        )

        self.assertIsNotNone(user)
        self.assertEqual(user.pk, self.user.pk)

    def test_authentication_with_invalid_password(self):
        user = authenticate(
            username="testuser",
            password="WrongPassword",
        )

        self.assertIsNone(user)

    def test_inactive_user_cannot_authenticate(self):
        self.user.is_active = False
        self.user.save()

        user = authenticate(
            username="testuser",
            password="TestPassword123!",
        )

        self.assertIsNone(user)

    def test_user_string_representation(self):
        self.assertEqual(
            str(self.user),
            "Test User",
        )

    def test_available_user_roles(self):
        self.assertEqual(
            set(User.Role.values),
            {
                "owner",
                "manager",
                "accountant",
                "cashier",
                "viewer",
            },
        )
