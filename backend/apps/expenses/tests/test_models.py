from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase

from apps.expenses.models import IncomeExpenseCategory


class IncomeExpenseCategoryTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.owner = get_user_model().objects.create_user(

            username="expense_test_owner",

            password="TestPassword123!",

            role="owner",
        )

    def create_category(self, **overrides):

        data = {

            "code": "RENT",

            "name_en": "Office Rent",

            "kind": IncomeExpenseCategory.Kind.EXPENSE,

            "created_by": self.owner,
        }

        data.update(overrides)

        return IncomeExpenseCategory.objects.create(**data)

    def test_create_expense_category(self):

        category = self.create_category()

        self.assertEqual(category.code, "RENT")

        self.assertEqual(category.name_en, "Office Rent")

        self.assertEqual(category.kind, "expense")

        self.assertEqual(category.created_by, self.owner)

        self.assertTrue(category.is_active)

    def test_create_income_category(self):

        category = self.create_category(

            code="OTHER-INCOME",

            name_en="Other Income",

            kind=IncomeExpenseCategory.Kind.INCOME,
        )

        self.assertEqual(category.kind, "income")

        self.assertTrue(category.is_active)

    def test_duplicate_code_is_rejected(self):

        self.create_category()

        with self.assertRaises(IntegrityError):

            with transaction.atomic():

                self.create_category()

    def test_invalid_code_is_rejected(self):

        for code in ("", "rent", "OFFICE RENT", "-RENT"):

            with self.subTest(code=code):

                with self.assertRaises(IntegrityError):

                    with transaction.atomic():

                        self.create_category(code=code)

    def test_empty_name_is_rejected(self):

        with self.assertRaises(IntegrityError):

            with transaction.atomic():

                self.create_category(name_en="")

    def test_invalid_category_kind_is_rejected(self):

        with self.assertRaises(IntegrityError):

            with transaction.atomic():

                self.create_category(kind="invalid")

    def test_optional_fields_have_defaults(self):

        category = self.create_category()

        self.assertEqual(category.name_fa, "")

        self.assertEqual(category.description, "")

        self.assertTrue(category.is_active)

        self.assertIsNotNone(category.created_at)

        self.assertIsNotNone(category.updated_at)

    def test_category_string_representation(self):

        category = self.create_category()

        self.assertEqual(

            str(category),

            "RENT - Office Rent",
        )
