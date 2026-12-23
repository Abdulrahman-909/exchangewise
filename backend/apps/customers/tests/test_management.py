from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase

from apps.accounting.models import Account
from apps.currencies.models import Currency
from apps.customers.models import Customer, CustomerAccount

from apps.customers.services.management import (
    create_customer,
    update_customer,
)

from apps.customers.services.accounts import (
    create_customer_account,
)

from apps.customers.services.balances import (
    get_customer_account_balance,
)

from apps.customers.services.exceptions import (
    CustomerPermissionError,
    CustomerValidationError,
    CustomerConflictError,
)


class CustomerManagementTests(TestCase):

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

        cls.cashier = User.objects.create_user(
            username="customer_test_cashier",
            password="TestPassword123!",
            role="cashier",
        )

        call_command("seed_currencies", verbosity=0)
        call_command("seed_accounts", verbosity=0)

        cls.afn = Currency.objects.get(code="AFN")
        cls.usd = Currency.objects.get(code="USD")

    def create_customer(self, code="CUS0001"):

        return create_customer(
            user=self.owner,
            code=code,
            name="Test Customer",
        )

    def create_account(self, customer, currency=None):

        return create_customer_account(
            user=self.owner,
            customer_id=customer.pk,
            currency_id=(currency or self.afn).pk,
        )

    def test_create_customer(self):

        customer = self.create_customer()

        self.assertEqual(customer.code, "CUS0001")
        self.assertEqual(customer.name, "Test Customer")
        self.assertEqual(customer.created_by, self.owner)
        self.assertTrue(customer.is_active)

    def test_normalizes_customer_code(self):

        customer = self.create_customer(" cus0001 ")

        self.assertEqual(customer.code, "CUS0001")

    def test_rejects_duplicate_customer_code(self):

        self.create_customer()

        with self.assertRaises(CustomerConflictError):
            self.create_customer("cus0001")

    def test_rejects_invalid_customer_code(self):

        with self.assertRaises(CustomerValidationError):
            self.create_customer("INVALID-CODE")

    def test_rejects_blank_customer_name(self):

        with self.assertRaises(CustomerValidationError):

            create_customer(
                user=self.owner,
                code="CUS0001",
                name="   ",
            )

    def test_manager_can_create_customer(self):

        customer = create_customer(
            user=self.manager,
            code="CUS0002",
            name="Manager Customer",
        )

        self.assertEqual(customer.created_by, self.manager)

    def test_cashier_cannot_create_customer(self):

        with self.assertRaises(CustomerPermissionError):

            create_customer(
                user=self.cashier,
                code="CUS0003",
                name="Unauthorized Customer",
            )

    def test_update_customer_profile(self):

        customer = self.create_customer()

        update_customer(
            user=self.owner,
            customer_id=customer.pk,
            name="Updated Customer",
            phone="0700000000",
            province="Kabul",
        )

        customer.refresh_from_db()

        self.assertEqual(customer.name, "Updated Customer")
        self.assertEqual(customer.phone, "0700000000")
        self.assertEqual(customer.province, "Kabul")
        self.assertEqual(customer.code, "CUS0001")

    def test_customer_code_cannot_be_updated(self):

        customer = self.create_customer()

        with self.assertRaises(CustomerValidationError):

            update_customer(
                user=self.owner,
                customer_id=customer.pk,
                code="CUS9999",
            )

    def test_database_protects_customer_identity(self):

        customer = self.create_customer()

        with self.assertRaises(IntegrityError):

            with transaction.atomic():

                Customer.objects.filter(
                    pk=customer.pk
                ).update(code="CUS9999")

        customer.refresh_from_db()

        self.assertEqual(customer.code, "CUS0001")

    def test_database_prevents_customer_deletion(self):

        customer = self.create_customer()

        with self.assertRaises(IntegrityError):

            with transaction.atomic():

                Customer.objects.filter(
                    pk=customer.pk
                ).delete()

        self.assertTrue(
            Customer.objects.filter(pk=customer.pk).exists()
        )

    def test_create_customer_currency_account(self):

        customer = self.create_customer()
        account = self.create_account(customer)

        self.assertEqual(account.customer, customer)
        self.assertEqual(account.currency, self.afn)

        receivable = account.receivable_account
        payable = account.payable_account

        self.assertEqual(
            receivable.code,
            "1300-AFN-CUS0001",
        )

        self.assertEqual(
            payable.code,
            "2100-AFN-CUS0001",
        )

        self.assertEqual(
            receivable.account_type,
            Account.AccountType.ASSET,
        )

        self.assertEqual(
            payable.account_type,
            Account.AccountType.LIABILITY,
        )

        self.assertEqual(receivable.parent.code, "1300")
        self.assertEqual(payable.parent.code, "2100")

        for ledger in (receivable, payable):

            self.assertEqual(ledger.currency, self.afn)
            self.assertTrue(ledger.is_postable)
            self.assertTrue(ledger.is_system)
            self.assertTrue(ledger.is_active)

    def test_multiple_customer_currencies(self):

        customer = self.create_customer()

        afn_account = self.create_account(customer, self.afn)
        usd_account = self.create_account(customer, self.usd)

        self.assertNotEqual(
            afn_account.receivable_account_id,
            usd_account.receivable_account_id,
        )

        self.assertEqual(
            CustomerAccount.objects.filter(
                customer=customer
            ).count(),
            2,
        )

    def test_rejects_duplicate_currency_account(self):

        customer = self.create_customer()

        self.create_account(customer)

        with self.assertRaises(CustomerConflictError):
            self.create_account(customer)

    def test_rejects_inactive_customer_account_creation(self):

        customer = self.create_customer()

        Customer.objects.filter(
            pk=customer.pk
        ).update(is_active=False)

        with self.assertRaises(CustomerValidationError):
            self.create_account(customer)

    def test_database_protects_currency_account_identity(self):

        customer = self.create_customer()

        account = self.create_account(customer)

        with self.assertRaises(IntegrityError):

            with transaction.atomic():

                CustomerAccount.objects.filter(
                    pk=account.pk
                ).update(currency=self.usd)

    def test_database_prevents_currency_account_deletion(self):

        customer = self.create_customer()

        account = self.create_account(customer)

        with self.assertRaises(IntegrityError):

            with transaction.atomic():

                CustomerAccount.objects.filter(
                    pk=account.pk
                ).delete()

    def test_new_customer_balance_is_zero(self):

        customer = self.create_customer()

        account = self.create_account(customer)

        balance = get_customer_account_balance(
            customer_account_id=account.pk,
        )

        self.assertEqual(balance["receivable"], Decimal("0"))
        self.assertEqual(balance["payable"], Decimal("0"))
        self.assertEqual(balance["net_balance"], Decimal("0"))

        self.assertEqual(
            balance["balance_type"],
            "balanced",
        )
