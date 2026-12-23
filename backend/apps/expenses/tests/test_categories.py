from django.contrib.auth import get_user_model
from django.test import TestCase

from apps.expenses.models import IncomeExpenseCategory

from apps.expenses.services.categories import (
    create_category,
    update_category,
)

from apps.expenses.services.exceptions import (
    ExpenseValidationError,
    ExpensePermissionError,
    ExpenseConflictError,
    ExpenseNotFoundError,
)


class CategoryServiceTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        User = get_user_model()

        cls.owner = User.objects.create_user(
            username="expense_owner",
            password="TestPassword123!",
            role="owner",
        )

        cls.manager = User.objects.create_user(
            username="expense_manager",
            password="TestPassword123!",
            role="manager",
        )

        cls.accountant = User.objects.create_user(
            username="expense_accountant",
            password="TestPassword123!",
            role="accountant",
        )

        cls.viewer = User.objects.create_user(
            username="expense_viewer",
            password="TestPassword123!",
            role="viewer",
        )

    def create(self, **overrides):

        data = {
            "user": self.owner,
            "code": "RENT",
            "name_en": "Office Rent",
            "kind": "expense",
        }

        data.update(overrides)

        return create_category(**data)

    def test_create_expense_category(self):

        category = self.create()

        self.assertEqual(category.kind, "expense")
        self.assertTrue(category.is_active)
        self.assertEqual(category.created_by, self.owner)

    def test_manager_can_create_income_category(self):

        category = self.create(
            user=self.manager,
            code="OTHER",
            name_en="Other Income",
            kind="income",
        )

        self.assertEqual(category.kind, "income")
        self.assertEqual(category.created_by, self.manager)

    def test_code_and_name_are_normalized(self):

        category = self.create(
            code=" rent ",
            name_en=" Office Rent ",
        )

        self.assertEqual(category.code, "RENT")
        self.assertEqual(category.name_en, "Office Rent")

    def test_duplicate_normalized_code_is_rejected(self):

        self.create()

        with self.assertRaises(ExpenseConflictError):

            self.create(code="rent")

    def test_invalid_codes_are_rejected(self):

        for value in ("", "-RENT", "OFFICE RENT", "A" * 21):

            with self.subTest(value=value):

                with self.assertRaises(ExpenseValidationError):

                    self.create(code=value)

    def test_invalid_kind_is_rejected(self):

        with self.assertRaises(ExpenseValidationError):

            self.create(kind="invalid")

    def test_empty_category_name_is_rejected(self):

        with self.assertRaises(ExpenseValidationError):

            self.create(name_en="   ")

    def test_read_only_users_cannot_create_categories(self):

        for user in (self.accountant, self.viewer):

            with self.subTest(user=user.username):

                with self.assertRaises(ExpensePermissionError):

                    self.create(user=user)

        self.assertEqual(
            IncomeExpenseCategory.objects.count(),
            0,
        )

    def test_update_category_details(self):

        category = self.create()

        result = update_category(
            user=self.manager,
            category_id=category.pk,
            name_en="Updated Rent",
            description="Monthly office rent",
        )

        self.assertEqual(result.name_en, "Updated Rent")
        self.assertEqual(result.description, "Monthly office rent")
        self.assertEqual(result.kind, "expense")
        self.assertEqual(result.code, "RENT")

    def test_category_can_be_deactivated_and_reactivated(self):

        category = self.create()

        result = update_category(
            user=self.owner,
            category_id=category.pk,
            is_active=False,
        )

        self.assertFalse(result.is_active)

        result = update_category(
            user=self.owner,
            category_id=category.pk,
            is_active=True,
        )

        self.assertTrue(result.is_active)

    def test_category_identity_cannot_be_changed(self):

        category = self.create()

        for changes in (
            {"code": "RENT2"},
            {"kind": "income"},
            {"created_by": self.manager},
        ):

            with self.subTest(changes=changes):

                with self.assertRaises(ExpenseValidationError):

                    update_category(
                        user=self.owner,
                        category_id=category.pk,
                        **changes,
                    )

    def test_active_status_requires_boolean(self):

        category = self.create()

        with self.assertRaises(ExpenseValidationError):

            update_category(
                user=self.owner,
                category_id=category.pk,
                is_active="false",
            )

    def test_read_only_users_cannot_update_categories(self):

        category = self.create()

        for user in (self.accountant, self.viewer):

            with self.subTest(user=user.username):

                with self.assertRaises(ExpensePermissionError):

                    update_category(
                        user=user,
                        category_id=category.pk,
                        name_en="Unauthorized update",
                    )

        category.refresh_from_db()

        self.assertEqual(category.name_en, "Office Rent")

    def test_unknown_category_is_rejected(self):

        with self.assertRaises(ExpenseNotFoundError):

            update_category(
                user=self.owner,
                category_id=999999,
                name_en="Unknown",
            )
