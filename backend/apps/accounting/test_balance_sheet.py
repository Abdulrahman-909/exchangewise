from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from apps.accounting.models import (
    Account,
    JournalEntry,
    JournalEntryLine,
)

from apps.currencies.models import Currency

from apps.accounting.services.posting import post_journal_entry
from apps.accounting.services.reversal import reverse_journal_entry
from apps.accounting.services.reports import get_trial_balance
from apps.accounting.services.balance_sheet import get_balance_sheet

from apps.accounting.services.exceptions import (
    InvalidCurrencyError,
    InvalidJournalEntryError,
)


class BalanceSheetTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.owner = get_user_model().objects.create_user(
            username="balance_sheet_owner",
            role="owner",
        )

        cls.today = timezone.localdate()
        cls.yesterday = cls.today - timedelta(days=1)

        cls.afn = Currency.objects.create(
            code="AFN",
            name_en="Afghani",
            name_fa="Afghani",
            decimal_places=2,
        )

        cls.usd = Currency.objects.create(
            code="USD",
            name_en="US Dollar",
            name_fa="Dollar",
            decimal_places=6,
        )

        cls.eur = Currency.objects.create(
            code="EUR",
            name_en="Euro",
            name_fa="Euro",
            decimal_places=2,
        )

        cls.cash = cls.create_account(
            "1100-AFN", "asset", cls.afn,
        )

        cls.receivable = cls.create_account(
            "1300-AFN", "asset", cls.afn,
        )

        cls.liability = cls.create_account(
            "2100-AFN", "liability", cls.afn,
        )

        cls.capital = cls.create_account(
            "3100-AFN", "equity", cls.afn,
        )

        cls.retained = cls.create_account(
            "3200-AFN", "equity", cls.afn,
        )

        cls.revenue = cls.create_account(
            "4100-AFN", "revenue", cls.afn,
        )

        cls.expense = cls.create_account(
            "5100-AFN", "expense", cls.afn,
        )

        cls.usd_cash = cls.create_account(
            "1100-USD", "asset", cls.usd,
        )

        cls.usd_capital = cls.create_account(
            "3100-USD", "equity", cls.usd,
        )

        cls.parent = Account.objects.create(
            code="1000",
            name_en="Assets",
            name_fa="Assets",
            account_type="asset",
            is_postable=False,
        )

        cls.post(
            cls.cash,
            cls.capital,
            "1000",
            cls.yesterday,
        )

        cls.income = cls.post(
            cls.cash,
            cls.revenue,
            "200",
            cls.today,
        )

        cls.post(
            cls.expense,
            cls.cash,
            "80",
            cls.today,
        )

        cls.post(
            cls.cash,
            cls.liability,
            "100",
            cls.today,
        )

        cls.post(
            cls.usd_cash,
            cls.usd_capital,
            "50.000000",
            cls.today,
        )


    @classmethod
    def create_account(
        cls,
        code,
        account_type,
        currency,
    ):

        return Account.objects.create(
            code=code,
            name_en=code,
            name_fa=code,
            account_type=account_type,
            currency=currency,
            is_postable=True,
        )


    @classmethod
    def post(
        cls,
        debit_account,
        credit_account,
        amount,
        entry_date,
    ):

        return post_journal_entry(
            user=cls.owner,
            description="Balance sheet test transaction",
            entry_date=entry_date,
            lines=[
                {
                    "account_id": debit_account.pk,
                    "debit": amount,
                },
                {
                    "account_id": credit_account.pk,
                    "credit": amount,
                },
            ],
        )


    def report(self, **filters):

        parameters = {
            "currency_code": "AFN",
            "as_of": self.today,
        }

        parameters.update(filters)

        return get_balance_sheet(
            **parameters,
        )["currencies"][0]


    def test_accounting_equation(self):

        report = self.report()

        self.assertEqual(
            report["total_assets"],
            Decimal("1220"),
        )

        self.assertEqual(
            report["total_liabilities"],
            Decimal("100"),
        )

        self.assertEqual(
            report["total_equity"],
            Decimal("1120"),
        )

        self.assertEqual(
            report["total_liabilities_and_equity"],
            Decimal("1220"),
        )

        self.assertEqual(
            report["difference"],
            Decimal("0"),
        )

        self.assertTrue(report["is_balanced"])


    def test_unclosed_earnings_are_included_in_equity(self):

        report = self.report()

        self.assertEqual(
            report["recorded_equity"],
            Decimal("1000"),
        )

        self.assertEqual(
            report["accumulated_revenue"],
            Decimal("200"),
        )

        self.assertEqual(
            report["accumulated_expenses"],
            Decimal("80"),
        )

        self.assertEqual(
            report["unclosed_earnings"],
            Decimal("120"),
        )

        self.assertEqual(
            report["total_equity"],
            Decimal("1120"),
        )


    def test_transferred_earnings_are_not_counted_twice(self):

        self.post(
            self.revenue,
            self.retained,
            "200",
            self.today,
        )

        self.post(
            self.retained,
            self.expense,
            "80",
            self.today,
        )

        report = self.report()

        self.assertEqual(
            report["recorded_equity"],
            Decimal("1120"),
        )

        self.assertEqual(
            report["unclosed_earnings"],
            Decimal("0"),
        )

        self.assertEqual(
            report["total_equity"],
            Decimal("1120"),
        )

        self.assertTrue(report["is_balanced"])


    def test_losses_reduce_equity(self):

        self.post(
            self.expense,
            self.cash,
            "500",
            self.today,
        )

        report = self.report()

        self.assertEqual(
            report["unclosed_earnings"],
            Decimal("-380"),
        )

        self.assertEqual(
            report["total_equity"],
            Decimal("620"),
        )

        self.assertEqual(
            report["total_assets"],
            Decimal("720"),
        )

        self.assertTrue(report["is_balanced"])


    def test_negative_equity_is_preserved(self):

        self.post(
            self.capital,
            self.liability,
            "1500",
            self.today,
        )

        report = self.report()

        self.assertEqual(
            report["total_equity"],
            Decimal("-380"),
        )

        self.assertEqual(
            report["total_liabilities"],
            Decimal("1600"),
        )

        self.assertTrue(report["is_balanced"])


    def test_receivables_are_classified_as_assets(self):

        self.post(
            self.receivable,
            self.cash,
            "300",
            self.today,
        )

        report = self.report()

        amounts = {
            row["account_code"]: row["amount"]
            for row in report["asset_accounts"]
        }

        self.assertEqual(
            amounts["1100-AFN"],
            Decimal("920"),
        )

        self.assertEqual(
            amounts["1300-AFN"],
            Decimal("300"),
        )

        self.assertEqual(
            report["total_assets"],
            Decimal("1220"),
        )


    def test_customer_deposit_is_not_revenue(self):

        self.post(
            self.cash,
            self.liability,
            "500",
            self.today,
        )

        report = self.report()

        self.assertEqual(
            report["total_assets"],
            Decimal("1720"),
        )

        self.assertEqual(
            report["total_liabilities"],
            Decimal("600"),
        )

        self.assertEqual(
            report["unclosed_earnings"],
            Decimal("120"),
        )


    def test_historical_balance_sheet(self):

        report = self.report(
            as_of=self.yesterday,
        )

        self.assertEqual(
            report["total_assets"],
            Decimal("1000"),
        )

        self.assertEqual(
            report["total_liabilities"],
            Decimal("0"),
        )

        self.assertEqual(
            report["unclosed_earnings"],
            Decimal("0"),
        )

        self.assertEqual(
            report["total_equity"],
            Decimal("1000"),
        )

        self.assertTrue(report["is_balanced"])


    def test_reversal_changes_balance_sheet_correctly(self):

        reverse_journal_entry(
            user=self.owner,
            entry_id=self.income.pk,
            reason="Balance sheet reversal test",
            reversal_date=self.today,
        )

        report = self.report()

        self.assertEqual(
            report["total_assets"],
            Decimal("1020"),
        )

        self.assertEqual(
            report["unclosed_earnings"],
            Decimal("-80"),
        )

        self.assertEqual(
            report["total_equity"],
            Decimal("920"),
        )

        self.assertTrue(report["is_balanced"])


    def test_draft_journal_is_excluded(self):

        draft = JournalEntry.objects.create(
            entry_number="BALANCE-SHEET-DRAFT-001",
            entry_date=self.today,
            description="Unposted transaction",
            status="draft",
            source_type="manual",
            created_by=self.owner,
        )

        JournalEntryLine.objects.create(
            journal_entry=draft,
            account=self.cash,
            line_number=1,
            debit=Decimal("9999"),
            credit=Decimal("0"),
        )

        JournalEntryLine.objects.create(
            journal_entry=draft,
            account=self.capital,
            line_number=2,
            debit=Decimal("0"),
            credit=Decimal("9999"),
        )

        report = self.report()

        self.assertEqual(
            report["total_assets"],
            Decimal("1220"),
        )

        self.assertEqual(
            report["recorded_equity"],
            Decimal("1000"),
        )


    def test_currency_balances_are_independent(self):

        result = get_balance_sheet()

        reports = {
            row["currency"]: row
            for row in result["currencies"]
        }

        self.assertEqual(
            result["currency_count"],
            3,
        )

        self.assertEqual(
            reports["AFN"]["total_assets"],
            Decimal("1220"),
        )

        self.assertEqual(
            reports["USD"]["total_assets"],
            Decimal("50"),
        )

        self.assertNotIn(
            "total_assets",
            result,
        )

        self.assertTrue(result["is_balanced"])


    def test_empty_currency_returns_zero_balances(self):

        report = self.report(
            currency_code="EUR",
        )

        self.assertEqual(
            report["asset_accounts"],
            [],
        )

        self.assertEqual(
            report["total_assets"],
            Decimal("0"),
        )

        self.assertEqual(
            report["total_equity"],
            Decimal("0"),
        )

        self.assertTrue(report["is_balanced"])


    def test_inactive_account_is_included(self):

        Account.objects.filter(
            pk=self.cash.pk,
        ).update(is_active=False)

        report = self.report()

        self.assertEqual(
            report["total_assets"],
            Decimal("1220"),
        )


    def test_inactive_currency_is_included(self):

        Currency.objects.filter(
            pk=self.usd.pk,
        ).update(is_active=False)

        report = self.report(
            currency_code="USD",
        )

        self.assertFalse(
            report["currency_is_active"],
        )

        self.assertEqual(
            report["total_assets"],
            Decimal("50"),
        )


    def test_optional_unused_accounts_exclude_groups(self):

        report = self.report(
            include_empty=True,
        )

        ids = {
            row["account_id"]
            for row in report["asset_accounts"]
        }

        self.assertIn(
            self.receivable.pk,
            ids,
        )

        self.assertNotIn(
            self.parent.pk,
            ids,
        )

        self.assertEqual(
            report["total_assets"],
            Decimal("1220"),
        )


    def test_exact_decimal_precision(self):

        self.post(
            self.usd_cash,
            self.usd_capital,
            "0.000001",
            self.today,
        )

        self.post(
            self.usd_cash,
            self.usd_capital,
            "0.000002",
            self.today,
        )

        report = self.report(
            currency_code="USD",
        )

        self.assertEqual(
            report["total_assets"],
            Decimal("50.000003"),
        )

        self.assertEqual(
            report["total_equity"],
            Decimal("50.000003"),
        )


    def test_accounting_difference_is_not_hidden(self):

        trial = get_trial_balance(
            currency_code="AFN",
        )

        row = next(
            row
            for row in trial["currencies"][0]["accounts"]
            if row["account_id"] == self.cash.pk
        )

        row["debit_balance"] += Decimal("1")

        with patch(
            "apps.accounting.services.balance_sheet.get_trial_balance",
            return_value=trial,
        ):

            report = self.report()

        self.assertEqual(
            report["difference"],
            Decimal("1"),
        )

        self.assertFalse(report["is_balanced"])


    def test_invalid_parameters_are_rejected(self):

        with self.assertRaises(InvalidCurrencyError):

            self.report(
                currency_code="ZZZ",
            )

        with self.assertRaises(InvalidJournalEntryError):

            self.report(
                as_of=self.today + timedelta(days=1),
            )

        with self.assertRaises(InvalidJournalEntryError):

            self.report(
                include_empty="true",
            )


    def test_report_does_not_create_financial_records(self):

        before_entries = JournalEntry.objects.count()

        before_lines = JournalEntryLine.objects.count()

        get_balance_sheet()

        self.report(
            include_empty=True,
        )

        self.assertEqual(
            JournalEntry.objects.count(),
            before_entries,
        )

        self.assertEqual(
            JournalEntryLine.objects.count(),
            before_lines,
        )
