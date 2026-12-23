from io import StringIO

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase

from apps.accounting.models import (
    Account,
    JournalEntry,
    JournalEntryLine,
)
from apps.currencies.models import Currency


class AccountSeedingTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        for code in ("AFN", "USD", "PKR", "EUR"):

            Currency.objects.create(
                code=code,
                name_en=code,
                name_fa=code,
                decimal_places=2,
                is_active=True,
            )

    def seed_accounts(self):

        output = StringIO()

        call_command(
            "seed_accounts",
            stdout=output,
        )

        return output.getvalue()

    def test_seed_creates_85_accounts(self):

        self.seed_accounts()

        self.assertEqual(
            Account.objects.count(),
            85,
        )

    def test_seed_creates_five_root_accounts(self):

        self.seed_accounts()

        self.assertEqual(
            Account.objects.filter(
                parent__isnull=True
            ).count(),
            5,
        )

    def test_seed_creates_16_account_groups(self):

        self.seed_accounts()

        self.assertEqual(
            Account.objects.filter(
                parent__isnull=False,
                is_postable=False,
            ).count(),
            16,
        )

    def test_seed_creates_64_postable_accounts(self):

        self.seed_accounts()

        self.assertEqual(
            Account.objects.filter(
                is_postable=True
            ).count(),
            64,
        )

    def test_seed_creates_21_non_postable_accounts(self):

        self.seed_accounts()

        self.assertEqual(
            Account.objects.filter(
                is_postable=False
            ).count(),
            21,
        )

    def test_seed_is_idempotent(self):

        self.seed_accounts()

        original_ids = list(
            Account.objects.order_by("id")
            .values_list("id", flat=True)
        )

        self.seed_accounts()

        current_ids = list(
            Account.objects.order_by("id")
            .values_list("id", flat=True)
        )

        self.assertEqual(
            original_ids,
            current_ids,
        )

        self.assertEqual(
            Account.objects.count(),
            85,
        )

    def test_all_seeded_accounts_are_system_accounts(self):

        self.seed_accounts()

        self.assertFalse(
            Account.objects.filter(
                is_system=False
            ).exists()
        )

    def test_all_seeded_accounts_are_active(self):

        self.seed_accounts()

        self.assertFalse(
            Account.objects.filter(
                is_active=False
            ).exists()
        )

    def test_postable_accounts_have_currency(self):

        self.seed_accounts()

        self.assertFalse(
            Account.objects.filter(
                is_postable=True,
                currency__isnull=True,
            ).exists()
        )

    def test_non_postable_accounts_have_no_currency(self):

        self.seed_accounts()

        self.assertFalse(
            Account.objects.filter(
                is_postable=False,
                currency__isnull=False,
            ).exists()
        )

    def test_cash_account_configuration(self):

        self.seed_accounts()

        account = Account.objects.get(
            code="1100-AFN"
        )

        self.assertEqual(
            account.account_type,
            Account.AccountType.ASSET,
        )

        self.assertEqual(
            account.currency.code,
            "AFN",
        )

        self.assertEqual(
            account.parent.code,
            "1100",
        )

        self.assertTrue(account.is_postable)

    def test_customer_deposit_account_configuration(self):

        self.seed_accounts()

        account = Account.objects.get(
            code="2100-USD"
        )

        self.assertEqual(
            account.account_type,
            Account.AccountType.LIABILITY,
        )

        self.assertEqual(
            account.currency.code,
            "USD",
        )

        self.assertEqual(
            account.parent.code,
            "2100",
        )

    def test_child_account_type_matches_parent(self):

        self.seed_accounts()

        accounts = Account.objects.filter(
            parent__isnull=False
        ).select_related("parent")

        for account in accounts:

            self.assertEqual(
                account.account_type,
                account.parent.account_type,
            )

    def test_inactive_currency_is_excluded(self):

        Currency.objects.filter(
            code="EUR"
        ).update(is_active=False)

        self.seed_accounts()

        self.assertEqual(
            Account.objects.count(),
            69,
        )

        self.assertFalse(
            Account.objects.filter(
                currency__code="EUR"
            ).exists()
        )

    def test_new_currency_creates_additional_accounts(self):

        self.seed_accounts()

        Currency.objects.create(
            code="GBP",
            name_en="British Pound",
            name_fa="British Pound",
            decimal_places=2,
            is_active=True,
        )

        self.seed_accounts()

        self.assertEqual(
            Account.objects.count(),
            101,
        )

        self.assertEqual(
            Account.objects.filter(
                currency__code="GBP"
            ).count(),
            16,
        )

    def test_no_active_currencies_raises_error(self):

        Currency.objects.all().update(
            is_active=False
        )

        with self.assertRaises(CommandError):

            self.seed_accounts()

        self.assertEqual(
            Account.objects.count(),
            0,
        )

    def test_configuration_conflict_is_rejected(self):

        currency = Currency.objects.get(code="AFN")

        Account.objects.create(
            code="1100-AFN",
            name_en="Conflicting Cash Account",
            name_fa="Conflicting Cash Account",
            account_type=Account.AccountType.ASSET,
            currency=currency,
            is_postable=True,
            is_system=False,
        )

        with self.assertRaises(CommandError):

            self.seed_accounts()

        self.assertEqual(
            Account.objects.count(),
            1,
        )

        account = Account.objects.get(
            code="1100-AFN"
        )

        self.assertFalse(account.is_system)

    def test_system_account_structure_is_protected(self):

        from django.db import IntegrityError, transaction

        self.seed_accounts()

        with self.assertRaisesMessage(
            IntegrityError,
            "System account structure cannot be modified.",
        ):

            with transaction.atomic():

                Account.objects.filter(
                    code="1100-AFN"
                ).update(is_system=False)

        account = Account.objects.get(
            code="1100-AFN"
        )

        self.assertTrue(account.is_system)

        self.assertEqual(
            Account.objects.count(),
            85,
        )

    def test_seeding_rolls_back_on_conflict(self):

        Account.objects.create(
            code="5300",
            name_en="Conflicting Account",
            name_fa="Conflicting Account",
            account_type=Account.AccountType.ASSET,
            is_system=False,
        )

        with self.assertRaises(CommandError):

            self.seed_accounts()

        self.assertEqual(
            Account.objects.count(),
            1,
        )

    def test_seeding_does_not_create_transactions(self):

        self.seed_accounts()

        self.assertEqual(
            JournalEntry.objects.count(),
            0,
        )

        self.assertEqual(
            JournalEntryLine.objects.count(),
            0,
        )

    def test_remittance_clearing_group_configuration(self):

        self.seed_accounts()

        group = Account.objects.get(code="1500")

        self.assertEqual(
            group.account_type,
            Account.AccountType.ASSET,
        )

        self.assertEqual(group.parent.code, "1000")
        self.assertIsNone(group.currency_id)
        self.assertFalse(group.is_postable)
        self.assertTrue(group.is_system)
        self.assertTrue(group.is_active)

    def test_remittance_clearing_currency_accounts(self):

        self.seed_accounts()

        for code in ("AFN", "USD", "EUR", "PKR"):

            with self.subTest(currency=code):

                account = Account.objects.get(
                    code=f"1500-{code}"
                )

                self.assertEqual(
                    account.account_type,
                    Account.AccountType.ASSET,
                )

                self.assertEqual(account.parent.code, "1500")
                self.assertEqual(account.currency.code, code)
                self.assertTrue(account.is_postable)
                self.assertTrue(account.is_system)
                self.assertTrue(account.is_active)


    def test_other_income_group_configuration(self):

        self.seed_accounts()

        group = Account.objects.get(code="4300")

        self.assertEqual(group.account_type, Account.AccountType.REVENUE)

        self.assertEqual(group.parent.code, "4000")

        self.assertIsNone(group.currency_id)

        self.assertFalse(group.is_postable)

        self.assertTrue(group.is_system)

        self.assertTrue(group.is_active)


    def test_other_income_currency_accounts(self):

        self.seed_accounts()

        for code in ("AFN", "USD", "EUR", "PKR"):

            with self.subTest(currency=code):

                account = Account.objects.get(code=f"4300-{code}")

                self.assertEqual(
                    account.account_type,
                    Account.AccountType.REVENUE,
                )

                self.assertEqual(account.parent.code, "4300")

                self.assertEqual(account.currency.code, code)

                self.assertTrue(account.is_postable)

                self.assertTrue(account.is_system)

                self.assertTrue(account.is_active)

