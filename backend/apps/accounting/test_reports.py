from datetime import datetime, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from apps.accounting.models import (
    Account,
    JournalEntry,
    JournalEntryLine,
)

from apps.currencies.models import Currency

from apps.accounting.services.reports import get_trial_balance

from apps.accounting.services.posting import post_journal_entry

from apps.accounting.services.reversal import reverse_journal_entry

from apps.accounting.services.exceptions import (
    InvalidCurrencyError,
    InvalidJournalEntryError,
)


class TrialBalanceTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.owner = get_user_model().objects.create_user(
            username="trial_balance_owner",
            role="owner",
        )

        cls.today = timezone.localdate()

        cls.yesterday = cls.today - timedelta(days=1)

        cls.older_date = cls.today - timedelta(days=2)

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
            decimal_places=2,
        )

        cls.eur = Currency.objects.create(
            code="EUR",
            name_en="Euro",
            name_fa="Euro",
            decimal_places=6,
        )

        cls.gbp = Currency.objects.create(
            code="GBP",
            name_en="British Pound",
            name_fa="Pound",
            decimal_places=2,
        )

        cls.cash = cls.create_account(
            "1100-AFN",
            "asset",
            cls.afn,
        )

        cls.capital = cls.create_account(
            "3100-AFN",
            "equity",
            cls.afn,
        )

        cls.revenue = cls.create_account(
            "4100-AFN",
            "revenue",
            cls.afn,
        )

        cls.expense = cls.create_account(
            "5100-AFN",
            "expense",
            cls.afn,
        )

        cls.liability = cls.create_account(
            "2100-AFN",
            "liability",
            cls.afn,
        )

        cls.empty_account = cls.create_account(
            "1300-AFN",
            "asset",
            cls.afn,
        )

        cls.usd_cash = cls.create_account(
            "1100-USD",
            "asset",
            cls.usd,
        )

        cls.usd_capital = cls.create_account(
            "3100-USD",
            "equity",
            cls.usd,
        )

        cls.eur_cash = cls.create_account(
            "1100-EUR",
            "asset",
            cls.eur,
        )

        cls.eur_capital = cls.create_account(
            "3100-EUR",
            "equity",
            cls.eur,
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
            "1000.00",
            cls.older_date,
        )

        cls.post(
            cls.cash,
            cls.revenue,
            "200.00",
            cls.today,
        )

        cls.post(
            cls.expense,
            cls.cash,
            "80.00",
            cls.today,
        )

        cls.post(
            cls.cash,
            cls.liability,
            "100.00",
            cls.today,
        )

        cls.post(
            cls.usd_cash,
            cls.usd_capital,
            "50.00",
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
            description="Trial balance test transaction",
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


    def report(self, currency_code="AFN", **kwargs):

        result = get_trial_balance(
            currency_code=currency_code,
            **kwargs,
        )

        return result["currencies"][0]


    def find_account(self, report, account):

        return next(
            row
            for row in report["accounts"]
            if row["account_id"] == account.pk
        )


    def test_trial_balance_totals(self):

        report = self.report()

        self.assertEqual(
            report["total_posted_debit"],
            Decimal("1380.00"),
        )

        self.assertEqual(
            report["total_posted_credit"],
            Decimal("1380.00"),
        )

        self.assertEqual(
            report["total_debit_balance"],
            Decimal("1300.00"),
        )

        self.assertEqual(
            report["total_credit_balance"],
            Decimal("1300.00"),
        )

        self.assertEqual(
            report["difference"],
            Decimal("0"),
        )

        self.assertTrue(report["is_balanced"])


    def test_individual_asset_balance(self):

        report = self.report()

        cash = self.find_account(
            report,
            self.cash,
        )

        self.assertEqual(
            cash["total_debit"],
            Decimal("1300"),
        )

        self.assertEqual(
            cash["total_credit"],
            Decimal("80"),
        )

        self.assertEqual(
            cash["debit_balance"],
            Decimal("1220"),
        )

        self.assertEqual(
            cash["credit_balance"],
            Decimal("0"),
        )


    def test_liability_credit_balance(self):

        row = self.find_account(
            self.report(),
            self.liability,
        )

        self.assertEqual(
            row["credit_balance"],
            Decimal("100"),
        )

        self.assertEqual(
            row["debit_balance"],
            Decimal("0"),
        )


    def test_currencies_are_reported_separately(self):

        result = get_trial_balance()

        reports = {
            report["currency"]: report
            for report in result["currencies"]
        }

        self.assertEqual(
            result["currency_count"],
            4,
        )

        self.assertEqual(
            reports["AFN"]["total_posted_debit"],
            Decimal("1380"),
        )

        self.assertEqual(
            reports["USD"]["total_posted_debit"],
            Decimal("50"),
        )

        self.assertNotIn(
            "total_posted_debit",
            result,
        )

        self.assertTrue(result["is_balanced"])


    def test_currency_filter(self):

        result = get_trial_balance(
            currency_code="USD",
        )

        self.assertEqual(
            result["currency_count"],
            1,
        )

        self.assertEqual(
            result["currencies"][0]["currency"],
            "USD",
        )

        self.assertEqual(
            result["currencies"][0]["total_debit_balance"],
            Decimal("50"),
        )


    def test_historical_date_excludes_later_movements(self):

        report = self.report(
            as_of=self.yesterday,
        )

        self.assertEqual(
            report["total_posted_debit"],
            Decimal("1000"),
        )

        self.assertEqual(
            report["total_debit_balance"],
            Decimal("1000"),
        )

        self.assertEqual(
            report["account_count"],
            2,
        )


    def test_draft_entries_are_excluded(self):

        draft = JournalEntry.objects.create(
            entry_number="TRIAL-DRAFT-001",
            entry_date=self.today,
            description="Unposted trial balance transaction",
            source_type="manual",
            status="draft",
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
            report["total_posted_debit"],
            Decimal("1380"),
        )


    def test_reversal_preserves_historical_balances(self):

        original = self.post(
            self.cash,
            self.revenue,
            "40.00",
            self.yesterday,
        )

        reverse_journal_entry(
            user=self.owner,
            entry_id=original.pk,
            reason="Trial balance reversal test",
            reversal_date=self.today,
        )

        historical = self.report(
            as_of=self.yesterday,
        )

        current = self.report(
            as_of=self.today,
        )

        historical_cash = self.find_account(
            historical,
            self.cash,
        )

        current_cash = self.find_account(
            current,
            self.cash,
        )

        self.assertEqual(
            historical_cash["debit_balance"],
            Decimal("1040"),
        )

        self.assertEqual(
            current_cash["debit_balance"],
            Decimal("1220"),
        )

        self.assertEqual(
            current["total_posted_debit"],
            Decimal("1460"),
        )

        self.assertTrue(current["is_balanced"])


    def test_zero_balance_with_movements_is_preserved(self):

        original = self.post(
            self.eur_cash,
            self.eur_capital,
            "20.00",
            self.yesterday,
        )

        reverse_journal_entry(
            user=self.owner,
            entry_id=original.pk,
            reason="Fully reversed transaction",
            reversal_date=self.today,
        )

        report = self.report("EUR")

        self.assertEqual(
            report["account_count"],
            2,
        )

        self.assertEqual(
            report["total_posted_debit"],
            Decimal("40"),
        )

        self.assertEqual(
            report["total_debit_balance"],
            Decimal("0"),
        )

        self.assertEqual(
            report["total_credit_balance"],
            Decimal("0"),
        )


    def test_inactive_accounts_remain_in_historical_reports(self):

        Account.objects.filter(
            pk=self.cash.pk,
        ).update(is_active=False)

        row = self.find_account(
            self.report(),
            self.cash,
        )

        self.assertEqual(
            row["debit_balance"],
            Decimal("1220"),
        )


    def test_inactive_currency_remains_available(self):

        Currency.objects.filter(
            pk=self.usd.pk,
        ).update(is_active=False)

        report = self.report("USD")

        self.assertFalse(
            report["currency_is_active"],
        )

        self.assertEqual(
            report["total_debit_balance"],
            Decimal("50"),
        )


    def test_empty_accounts_and_groups(self):

        default_report = self.report()

        complete_report = self.report(
            include_empty=True,
        )

        default_ids = {
            row["account_id"]
            for row in default_report["accounts"]
        }

        complete_ids = {
            row["account_id"]
            for row in complete_report["accounts"]
        }

        self.assertNotIn(
            self.empty_account.pk,
            default_ids,
        )

        self.assertIn(
            self.empty_account.pk,
            complete_ids,
        )

        self.assertNotIn(
            self.parent.pk,
            complete_ids,
        )

        self.assertEqual(
            complete_report["total_posted_debit"],
            default_report["total_posted_debit"],
        )


    def test_currency_without_accounts_returns_empty_report(self):

        report = self.report("GBP")

        self.assertEqual(
            report["accounts"],
            [],
        )

        self.assertEqual(
            report["account_count"],
            0,
        )

        self.assertEqual(
            report["total_debit_balance"],
            Decimal("0"),
        )

        self.assertTrue(report["is_balanced"])


    def test_exact_six_decimal_precision(self):

        self.post(
            self.eur_cash,
            self.eur_capital,
            "0.000001",
            self.today,
        )

        self.post(
            self.eur_cash,
            self.eur_capital,
            "0.000002",
            self.today,
        )

        report = self.report("EUR")

        self.assertEqual(
            report["total_debit_balance"],
            Decimal("0.000003"),
        )

        self.assertEqual(
            report["total_credit_balance"],
            Decimal("0.000003"),
        )


    def test_invalid_currency_rejected(self):

        for value in (
            "",
            "afn",
            "XXXX",
            "ZZZ",
            123,
            True,
        ):

            with self.subTest(value=value):

                with self.assertRaises(
                    InvalidCurrencyError,
                ):

                    get_trial_balance(
                        currency_code=value,
                    )


    def test_invalid_report_date_rejected(self):

        for value in (
            "2026-12-24",
            True,
            123,
            datetime.now(),
            self.today + timedelta(days=1),
        ):

            with self.subTest(value=value):

                with self.assertRaises(
                    InvalidJournalEntryError,
                ):

                    get_trial_balance(
                        as_of=value,
                    )


    def test_invalid_include_empty_rejected(self):

        for value in (
            None,
            "true",
            1,
            0,
        ):

            with self.subTest(value=value):

                with self.assertRaises(
                    InvalidJournalEntryError,
                ):

                    get_trial_balance(
                        include_empty=value,
                    )


    def test_report_does_not_create_financial_records(self):

        before_entries = JournalEntry.objects.count()

        before_lines = JournalEntryLine.objects.count()

        get_trial_balance()

        get_trial_balance(
            include_empty=True,
            as_of=self.yesterday,
        )

        self.assertEqual(
            JournalEntry.objects.count(),
            before_entries,
        )

        self.assertEqual(
            JournalEntryLine.objects.count(),
            before_lines,
        )
