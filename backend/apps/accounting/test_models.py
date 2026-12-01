from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError
from django.test import TestCase

from apps.accounting.models import Account
from apps.currencies.models import Currency


class AccountModelTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.afn = Currency.objects.create(
            code="AFN",
            name_en="Afghan Afghani",
            name_fa="Afghani",
            decimal_places=2,
            is_active=True,
        )

        cls.root = Account.objects.create(
            code="1000",
            name_en="Assets",
            name_fa="Assets",
            account_type=Account.AccountType.ASSET,
            is_postable=False,
            is_system=True,
        )

    def create_account(self, **overrides):

        data = {
            "code": "1100-AFN",
            "name_en": "Cash AFN",
            "name_fa": "Cash AFN",
            "account_type": Account.AccountType.ASSET,
            "currency": self.afn,
            "parent": self.root,
            "is_postable": True,
            "is_system": True,
        }

        data.update(overrides)

        return Account.objects.create(**data)

    def test_create_account(self):

        account = self.create_account()

        self.assertEqual(account.code, "1100-AFN")
        self.assertEqual(account.currency, self.afn)
        self.assertTrue(account.is_postable)
        self.assertTrue(account.is_active)

    def test_account_string_representation(self):

        account = self.create_account()

        self.assertEqual(
            str(account),
            "1100-AFN - Cash AFN",
        )

    def test_duplicate_account_code_rejected(self):

        self.create_account()

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                self.create_account()

    def test_invalid_account_type_rejected(self):

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                self.create_account(
                    account_type="invalid"
                )

    def test_postable_account_requires_currency(self):

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                self.create_account(currency=None)

    def test_non_postable_account_without_currency(self):

        account = self.create_account(
            currency=None,
            is_postable=False,
        )

        self.assertIsNone(account.currency)
        self.assertFalse(account.is_postable)

    def test_account_cannot_be_own_parent(self):

        account = self.create_account()

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Account.objects.filter(
                    pk=account.pk
                ).update(parent_id=account.pk)

    def test_asset_normal_balance(self):

        account = self.create_account(
            account_type=Account.AccountType.ASSET
        )

        self.assertEqual(
            account.normal_balance,
            "debit",
        )

    def test_expense_normal_balance(self):

        account = self.create_account(
            account_type=Account.AccountType.EXPENSE,
            parent=None,
        )

        self.assertEqual(
            account.normal_balance,
            "debit",
        )

    def test_liability_normal_balance(self):

        account = self.create_account(
            account_type=Account.AccountType.LIABILITY,
            parent=None,
        )

        self.assertEqual(
            account.normal_balance,
            "credit",
        )

    def test_equity_normal_balance(self):

        account = self.create_account(
            account_type=Account.AccountType.EQUITY,
            parent=None,
        )

        self.assertEqual(
            account.normal_balance,
            "credit",
        )

    def test_revenue_normal_balance(self):

        account = self.create_account(
            account_type=Account.AccountType.REVENUE,
            parent=None,
        )

        self.assertEqual(
            account.normal_balance,
            "credit",
        )

    def test_parent_child_relationship(self):

        account = self.create_account()

        self.assertEqual(
            account.parent,
            self.root,
        )

        self.assertIn(
            account,
            self.root.children.all(),
        )

    def test_parent_with_children_cannot_be_deleted(self):

        self.create_account()

        with self.assertRaises(ProtectedError):
            self.root.delete()

    def test_currency_with_accounts_cannot_be_deleted(self):

        self.create_account()

        with self.assertRaises(ProtectedError):
            self.afn.delete()

    def test_account_can_be_deactivated(self):

        account = self.create_account()

        account.is_active = False

        account.save(
            update_fields=["is_active", "updated_at"]
        )

        account.refresh_from_db()

        self.assertFalse(account.is_active)
