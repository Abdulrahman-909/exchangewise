from decimal import Decimal
from uuid import uuid4

from django.contrib.auth import get_user_model

from rest_framework.test import APIClient

from apps.accounting.models import Account
from apps.accounting.services.balances import get_account_balance

from apps.expenses.models import (
    IncomeExpenseCategory,
    IncomeExpenseTransaction,
)

from .test_protection import IncomeExpenseFixture


class IncomeExpenseAPITests(IncomeExpenseFixture):

    categories_url = "/api/expenses/categories/"

    transactions_url = "/api/expenses/transactions/"

    @classmethod
    def setUpTestData(cls):

        super().setUpTestData()

        cls.accountant = get_user_model().objects.create_user(

            username="m09_accountant",

            password="TestPassword123!",

            role="accountant",
        )

        cls.cashier = get_user_model().objects.create_user(

            username="m09_cashier",

            password="TestPassword123!",

            role="cashier",
        )

    def setUp(self):

        self.client = APIClient()

        self.client.force_authenticate(
            user=self.owner,
        )

    def category_payload(self, **overrides):

        data = {

            "code": "INTERNET",

            "name_en": "Internet Expense",

            "kind": "expense",
        }

        data.update(overrides)

        return data

    def transaction_payload(self, **overrides):

        data = {

            "reference": str(uuid4()),

            "category_id": self.income_category.pk,

            "currency_id": self.currency.pk,

            "operation": "income",

            "amount": "100.00",

            "session_id": self.session.pk,

            "external_reference": "M09-API-TEST",

            "notes": "API financial test",
        }

        data.update(overrides)

        return data

    def create_transaction(self, **overrides):

        response = self.client.post(

            self.transactions_url,

            self.transaction_payload(**overrides),

            format="json",
        )

        self.assertEqual(

            response.status_code,

            201,

            response.data,
        )

        return response.data

    def reverse_url(self, transaction_id):

        return (
            f"{self.transactions_url}"
            f"{transaction_id}/reverse/"
        )

    def reversal_payload(self, **overrides):

        data = {

            "reference": str(uuid4()),

            "session_id": self.session.pk,

            "reason": "API reversal test",
        }

        data.update(overrides)

        return data

    def balance(self, code):

        return get_account_balance(

            account_id=Account.objects.get(
                code=code
            ).pk,
        )

    def test_create_category(self):

        response = self.client.post(

            self.categories_url,

            self.category_payload(),

            format="json",
        )

        self.assertEqual(
            response.status_code,
            201,
            response.data,
        )

        self.assertEqual(response.data["code"], "INTERNET")

        self.assertEqual(response.data["kind"], "expense")

        self.assertTrue(response.data["is_active"])

    def test_list_categories(self):

        response = self.client.get(
            self.categories_url,
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(response.data["count"], 2)

    def test_filter_categories_by_kind(self):

        response = self.client.get(

            self.categories_url,

            {"kind": "income"},
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(response.data["count"], 1)

        self.assertEqual(
            response.data["results"][0]["kind"],
            "income",
        )

    def test_category_search(self):

        response = self.client.get(

            self.categories_url,

            {"search": "Rent"},
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(response.data["count"], 1)

        self.assertEqual(
            response.data["results"][0]["code"],
            "RENT",
        )

    def test_duplicate_category_returns_conflict(self):

        response = self.client.post(

            self.categories_url,

            self.category_payload(code="RENT"),

            format="json",
        )

        self.assertEqual(response.status_code, 409)

    def test_edit_and_deactivate_category(self):

        response = self.client.patch(

            f"{self.categories_url}{self.expense_category.pk}/",

            {
                "name_en": "Updated Office Rent",
                "is_active": False,
            },

            format="json",
        )

        self.assertEqual(
            response.status_code,
            200,
            response.data,
        )

        self.assertEqual(
            response.data["name_en"],
            "Updated Office Rent",
        )

        self.assertFalse(response.data["is_active"])

    def test_category_kind_cannot_be_modified(self):

        response = self.client.patch(

            f"{self.categories_url}{self.expense_category.pk}/",

            {"kind": "income"},

            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_create_income_transaction(self):

        result = self.create_transaction()

        self.assertEqual(result["operation"], "income")

        self.assertEqual(result["amount"], "100.000000")

        self.assertEqual(result["cash_operation"], "cash_in")

        self.assertEqual(result["currency_code"], "USD")

        self.assertTrue(result["journal_number"])

        self.assertEqual(
            self.balance("1100-USD"),
            Decimal("1100"),
        )

    def test_create_expense_transaction(self):

        result = self.create_transaction(

            category_id=self.expense_category.pk,

            operation="expense",
        )

        self.assertEqual(result["cash_operation"], "cash_out")

        self.assertEqual(
            self.balance("1100-USD"),
            Decimal("900"),
        )

        self.assertEqual(
            self.balance("5100-USD"),
            Decimal("100"),
        )

    def test_money_must_be_supplied_as_string(self):

        for amount in (100, 100.5, True):

            with self.subTest(amount=amount):

                response = self.client.post(

                    self.transactions_url,

                    self.transaction_payload(amount=amount),

                    format="json",
                )

                self.assertEqual(
                    response.status_code,
                    400,
                )

        self.assertEqual(
            IncomeExpenseTransaction.objects.count(),
            0,
        )

    def test_invalid_amounts_are_rejected(self):

        for amount in ("0", "-1", "1.001", "NaN"):

            with self.subTest(amount=amount):

                response = self.client.post(

                    self.transactions_url,

                    self.transaction_payload(amount=amount),

                    format="json",
                )

                self.assertEqual(
                    response.status_code,
                    400,
                )

    def test_unknown_input_fields_are_rejected(self):

        response = self.client.post(

            self.transactions_url,

            self.transaction_payload(journal_entry_id=1),

            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_exact_retry_returns_same_transaction(self):

        payload = self.transaction_payload()

        first = self.client.post(

            self.transactions_url,

            payload,

            format="json",
        )

        second = self.client.post(

            self.transactions_url,

            payload,

            format="json",
        )

        self.assertEqual(first.status_code, 201, first.data)

        self.assertEqual(second.status_code, 201, second.data)

        self.assertEqual(first.data["id"], second.data["id"])

        self.assertEqual(
            IncomeExpenseTransaction.objects.count(),
            1,
        )

    def test_conflicting_reference_returns_409(self):

        reference = str(uuid4())

        self.create_transaction(reference=reference)

        response = self.client.post(

            self.transactions_url,

            self.transaction_payload(

                reference=reference,

                amount="200.00",
            ),

            format="json",
        )

        self.assertEqual(response.status_code, 409)

    def test_insufficient_cash_is_rejected(self):

        response = self.client.post(

            self.transactions_url,

            self.transaction_payload(

                category_id=self.expense_category.pk,

                operation="expense",

                amount="1001.00",
            ),

            format="json",
        )

        self.assertEqual(response.status_code, 400)

        self.assertEqual(
            self.balance("1100-USD"),
            Decimal("1000"),
        )

    def test_transaction_reference_filter(self):

        first = self.create_transaction()

        self.create_transaction()

        response = self.client.get(

            self.transactions_url,

            {"reference": first["reference"]},
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(response.data["count"], 1)

        self.assertEqual(
            response.data["results"][0]["id"],
            first["id"],
        )

    def test_transaction_pagination(self):

        self.create_transaction()

        self.create_transaction()

        response = self.client.get(

            self.transactions_url,

            {
                "page": 1,
                "page_size": 1,
            },
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(response.data["count"], 2)

        self.assertEqual(response.data["total_pages"], 2)

        self.assertTrue(response.data["has_next"])

        self.assertEqual(len(response.data["results"]), 1)

    def test_invalid_date_range_is_rejected(self):

        response = self.client.get(

            self.transactions_url,

            {
                "date_from": "2026-12-31",
                "date_to": "2026-12-01",
            },
        )

        self.assertEqual(response.status_code, 400)

    def test_transaction_detail(self):

        original = self.create_transaction()

        response = self.client.get(

            f"{self.transactions_url}{original['id']}/",
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.data["id"],
            original["id"],
        )

    def test_transaction_reversal(self):

        original = self.create_transaction()

        response = self.client.post(

            self.reverse_url(original["id"]),

            self.reversal_payload(),

            format="json",
        )

        self.assertEqual(
            response.status_code,
            201,
            response.data,
        )

        self.assertEqual(response.data["operation"], "reversal")

        self.assertEqual(
            response.data["reversal_of_id"],
            original["id"],
        )

        self.assertEqual(
            self.balance("4300-USD"),
            Decimal("0"),
        )

        original_response = self.client.get(

            f"{self.transactions_url}{original['id']}/",
        )

        self.assertEqual(

            original_response.data["reversal_transaction_id"],

            response.data["id"],
        )

    def test_reversal_requires_reason(self):

        original = self.create_transaction()

        response = self.client.post(

            self.reverse_url(original["id"]),

            self.reversal_payload(reason=""),

            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_duplicate_reversal_returns_conflict(self):

        original = self.create_transaction()

        url = self.reverse_url(original["id"])

        first = self.client.post(

            url,

            self.reversal_payload(),

            format="json",
        )

        self.assertEqual(first.status_code, 201, first.data)

        second = self.client.post(

            url,

            self.reversal_payload(),

            format="json",
        )

        self.assertEqual(second.status_code, 409)

    def test_accountant_has_read_only_access(self):

        original = self.create_transaction()

        self.client.force_authenticate(
            user=self.accountant,
        )

        self.assertEqual(

            self.client.get(
                self.categories_url
            ).status_code,

            200,
        )

        self.assertEqual(

            self.client.get(
                self.transactions_url
            ).status_code,

            200,
        )

        response = self.client.post(

            self.transactions_url,

            self.transaction_payload(),

            format="json",
        )

        self.assertEqual(response.status_code, 403)

        response = self.client.post(

            self.reverse_url(original["id"]),

            self.reversal_payload(),

            format="json",
        )

        self.assertEqual(response.status_code, 403)

    def test_cashier_and_viewer_are_denied(self):

        for user in (self.cashier, self.viewer):

            with self.subTest(user=user.username):

                self.client.force_authenticate(user=user)

                response = self.client.get(
                    self.transactions_url,
                )

                self.assertEqual(response.status_code, 403)

    def test_unauthenticated_access_is_denied(self):

        self.client.force_authenticate(user=None)

        response = self.client.get(
            self.transactions_url,
        )

        self.assertIn(response.status_code, (401, 403))

    def test_missing_transaction_returns_404(self):

        response = self.client.get(

            f"{self.transactions_url}999999/",
        )

        self.assertEqual(response.status_code, 404)
