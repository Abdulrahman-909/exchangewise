from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase

from rest_framework.test import APIClient

from apps.accounting.models import Account
from apps.currencies.models import Currency
from apps.customers.models import Customer, CustomerAccount


class CustomerAPITests(TestCase):

    @classmethod
    def setUpTestData(cls):

        User = get_user_model()

        cls.owner = User.objects.create_user(
            username="customer_test_owner",
            password="TestPassword123!",
            role="owner",
        )

        cls.manager = User.objects.create_user(
            username="customer_test_manager",
            password="TestPassword123!",
            role="manager",
        )

        cls.accountant = User.objects.create_user(
            username="customer_test_accountant",
            password="TestPassword123!",
            role="accountant",
        )

        cls.cashier = User.objects.create_user(
            username="customer_test_cashier",
            password="TestPassword123!",
            role="cashier",
        )

        cls.viewer = User.objects.create_user(
            username="customer_test_viewer",
            password="TestPassword123!",
            role="viewer",
        )

        call_command("seed_currencies", verbosity=0)
        call_command("seed_accounts", verbosity=0)

        cls.afn = Currency.objects.get(code="AFN")
        cls.usd = Currency.objects.get(code="USD")

    def setUp(self):

        self.client = APIClient()
        self.client.force_authenticate(user=self.owner)

    def create_customer(self, code="CUS0001"):

        response = self.client.post(
            "/api/customers/",
            {
                "code": code,
                "name": "Demo Customer",
                "province": "Kabul",
                "city": "Kabul",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code, 201, response.data
        )

        return response.data["id"]

    def create_account(self, customer_id, currency=None):

        currency = currency or self.afn

        response = self.client.post(
            "/api/customers/accounts/",
            {
                "customer_id": customer_id,
                "currency_id": currency.pk,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code, 201, response.data
        )

        return response.data["id"]

    def test_create_customer(self):

        customer_id = self.create_customer()

        customer = Customer.objects.get(pk=customer_id)

        self.assertEqual(customer.code, "CUS0001")
        self.assertEqual(customer.created_by, self.owner)

    def test_duplicate_customer(self):

        self.create_customer()

        response = self.client.post(
            "/api/customers/",
            {
                "code": "CUS0001",
                "name": "Duplicate",
                "province": "Kabul",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 409)
        self.assertEqual(Customer.objects.count(), 1)

    def test_customer_list_and_search(self):

        self.create_customer("CUS0001")
        self.create_customer("CUS0002")

        response = self.client.get(
            "/api/customers/",
            {"search": "CUS0001"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)

    def test_customer_detail_and_update(self):

        customer_id = self.create_customer()

        url = f"/api/customers/{customer_id}/"

        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)

        response = self.client.patch(
            url,
            {"name": "Updated Demo Customer"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            Customer.objects.get(pk=customer_id).name,
            "Updated Demo Customer",
        )

    def test_customer_code_cannot_be_updated(self):

        customer_id = self.create_customer()

        response = self.client.patch(
            f"/api/customers/{customer_id}/",
            {"code": "NEWCODE"},
            format="json",
        )

        self.assertEqual(response.status_code, 400)

        self.assertEqual(
            Customer.objects.get(pk=customer_id).code,
            "CUS0001",
        )

    def test_create_multiple_currency_accounts(self):

        customer_id = self.create_customer()

        initial_count = Account.objects.count()

        self.create_account(customer_id, self.afn)
        self.create_account(customer_id, self.usd)

        self.assertEqual(
            CustomerAccount.objects.count(), 2
        )

        self.assertEqual(
            Account.objects.count(),
            initial_count + 4,
        )

    def test_duplicate_currency_account(self):

        customer_id = self.create_customer()

        self.create_account(customer_id)

        initial_count = Account.objects.count()

        response = self.client.post(
            "/api/customers/accounts/",
            {
                "customer_id": customer_id,
                "currency_id": self.afn.pk,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 409)

        self.assertEqual(
            Account.objects.count(), initial_count
        )

    def test_account_detail_and_list(self):

        customer_id = self.create_customer()
        account_id = self.create_account(customer_id)

        response = self.client.get(
            f"/api/customers/accounts/{account_id}/"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["currency"], "AFN")

        response = self.client.get(
            "/api/customers/accounts/",
            {"customer_id": customer_id},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)

    def test_initial_balance(self):

        customer_id = self.create_customer()
        account_id = self.create_account(customer_id)

        response = self.client.get(
            f"/api/customers/accounts/{account_id}/balance/"
        )

        self.assertEqual(response.status_code, 200)

        for field in (
            "receivable",
            "payable",
            "net_balance",
        ):
            self.assertEqual(
                Decimal(response.data[field]),
                Decimal("0"),
            )

        self.assertEqual(
            response.data["balance_type"],
            "balanced",
        )

    def test_empty_statement(self):

        customer_id = self.create_customer()
        account_id = self.create_account(customer_id)

        response = self.client.get(
            f"/api/customers/accounts/{account_id}/statement/"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 0)

    def test_manager_permissions(self):

        self.client.force_authenticate(
            user=self.manager
        )

        customer_id = self.create_customer()
        self.create_account(customer_id)

    def test_accountant_read_only(self):

        customer_id = self.create_customer()
        account_id = self.create_account(customer_id)

        self.client.force_authenticate(
            user=self.accountant
        )

        for url in (
            "/api/customers/",
            f"/api/customers/{customer_id}/",
            "/api/customers/accounts/",
            f"/api/customers/accounts/{account_id}/balance/",
            f"/api/customers/accounts/{account_id}/statement/",
        ):
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200)

        response = self.client.post(
            "/api/customers/",
            {},
            format="json",
        )

        self.assertEqual(response.status_code, 403)

        response = self.client.patch(
            f"/api/customers/{customer_id}/",
            {"name": "Forbidden Update"},
            format="json",
        )

        self.assertEqual(response.status_code, 403)

        response = self.client.post(
            "/api/customers/accounts/",
            {
                "customer_id": customer_id,
                "currency_id": self.usd.pk,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 403)

    def test_cashier_and_viewer_denied(self):

        for user in (self.cashier, self.viewer):

            self.client.force_authenticate(user=user)

            response = self.client.get("/api/customers/")

            self.assertEqual(response.status_code, 403)

    def test_invalid_input(self):

        response = self.client.post(
            "/api/customers/",
            {
                "code": "INVALID CODE",
                "name": "",
                "province": "",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_missing_customer(self):

        response = self.client.get(
            "/api/customers/999999/"
        )

        self.assertEqual(response.status_code, 404)

    def test_direct_customer_posting_is_blocked(self):

        from uuid import uuid4

        from django.db import IntegrityError, transaction

        from apps.accounting.models import JournalEntry
        from apps.accounting.services.posting import post_journal_entry
        from apps.customers.services.balances import get_customer_account_balance

        customer_id = self.create_customer()
        account_id = self.create_account(customer_id)

        mapping = CustomerAccount.objects.get(pk=account_id)

        capital = Account.objects.get(code="3100-AFN")
        expense = Account.objects.get(code="5100-AFN")

        initial_count = JournalEntry.objects.count()

        cases = (
            (
                "receivable",
                mapping.receivable_account,
                capital,
            ),
            (
                "payable",
                expense,
                mapping.payable_account,
            ),
        )

        for label, debit_account, credit_account in cases:

            with self.subTest(account_type=label):

                with self.assertRaisesMessage(
                    IntegrityError,
                    "Managed customer accounts require an authorized customer operation.",
                ):
                    with transaction.atomic():

                        post_journal_entry(
                            user=self.owner,
                            description="Unauthorized customer posting test",
                            source_type=JournalEntry.SourceType.MANUAL,
                            source_reference=str(uuid4()),
                            lines=[
                                {
                                    "account_id": debit_account.pk,
                                    "debit": Decimal("1000"),
                                },
                                {
                                    "account_id": credit_account.pk,
                                    "credit": Decimal("1000"),
                                },
                            ],
                        )

                self.assertEqual(
                    JournalEntry.objects.count(),
                    initial_count,
                )

                balance = get_customer_account_balance(
                    customer_account_id=mapping.pk,
                )

                self.assertEqual(
                    balance["receivable"],
                    Decimal("0"),
                )

                self.assertEqual(
                    balance["payable"],
                    Decimal("0"),
                )

                self.assertEqual(
                    balance["net_balance"],
                    Decimal("0"),
                )

                self.assertEqual(
                    balance["balance_type"],
                    "balanced",
                )


    def test_create_customer_without_optional_fields(self):

        response = self.client.post(
            "/api/customers/",
            {
                "code": "CUS0005",
                "name": "Minimal Customer",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code, 201, response.data
        )

        self.assertEqual(response.data["province"], "")
        self.assertEqual(response.data["phone"], "")


    def test_search_customer_by_phone(self):

        customer_id = self.create_customer()

        response = self.client.patch(
            f"/api/customers/{customer_id}/",
            {"phone": "0700123456"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        response = self.client.get(
            "/api/customers/",
            {"search": "0700123456"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(
            response.data["results"][0]["id"],
            customer_id,
        )


    def test_reject_unauthorized_profile_fields(self):

        response = self.client.post(
            "/api/customers/",
            {
                "code": "CUS0006",
                "name": "Invalid Customer",
                "is_active": False,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertFalse(
            Customer.objects.filter(code="CUS0006").exists()
        )
