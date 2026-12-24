from datetime import timedelta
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

from apps.accounting.services.posting import post_journal_entry
from apps.accounting.services.reversal import reverse_journal_entry

from apps.accounting.services.daily_reports import (
    get_daily_financial_report,
)

from apps.accounting.services.exceptions import (
    InvalidCurrencyError,
    InvalidJournalEntryError,
)


class DailyFinancialReportTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.owner = get_user_model().objects.create_user(
            username="daily_report_owner",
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
            decimal_places=6,
        )

        cls.cash_group = Account.objects.create(
            code="1100",
            name_en="Cash",
            name_fa="Cash",
            account_type="asset",
            is_postable=False,
        )

        cls.nested_group = Account.objects.create(
            code="1100-REGISTERS",
            name_en="Additional registers",
            name_fa="Additional registers",
            account_type="asset",
            parent=cls.cash_group,
            is_postable=False,
        )

        cls.cash = cls.create_account(
            "1100-AFN",
            "asset",
            cls.afn,
            cls.cash_group,
        )

        cls.other_cash = cls.create_account(
            "REGISTER-AFN",
            "asset",
            cls.afn,
            cls.nested_group,
        )

        cls.receivable = cls.create_account(
            "1300-AFN",
            "asset",
            cls.afn,
        )

        cls.liability = cls.create_account(
            "2100-AFN",
            "liability",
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

        cls.unused_cash = cls.create_account(
            "REGISTER-UNUSED-AFN",
            "asset",
            cls.afn,
            cls.cash_group,
        )

        cls.usd_cash = cls.create_account(
            "1100-USD",
            "asset",
            cls.usd,
            cls.cash_group,
        )

        cls.usd_capital = cls.create_account(
            "3100-USD",
            "equity",
            cls.usd,
        )

        cls.post(
            cls.cash,
            cls.capital,
            "1000",
            cls.older_date,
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
            cls.receivable,
            cls.cash,
            "50",
            cls.today,
        )

        cls.post(
            cls.other_cash,
            cls.cash,
            "30",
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
        parent=None,
    ):

        return Account.objects.create(
            code=code,
            name_en=code,
            name_fa=code,
            account_type=account_type,
            currency=currency,
            parent=parent,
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
            description="Daily financial reporting test",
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
            "report_date": self.today,
        }

        parameters.update(filters)

        return get_daily_financial_report(
            **parameters,
        )["currencies"][0]


    def find_account(self, report, account):

        return next(
            row
            for row in report["accounts"]
            if row["account_id"] == account.pk
        )


    def test_daily_cash_reconciliation(self):

        report = self.report()

        self.assertEqual(
            report["opening_cash"],
            Decimal("1000"),
        )

        self.assertEqual(
            report["cash_debit"],
            Decimal("330"),
        )

        self.assertEqual(
            report["cash_credit"],
            Decimal("160"),
        )

        self.assertEqual(
            report["net_cash_movement"],
            Decimal("170"),
        )

        self.assertEqual(
            report["closing_cash"],
            Decimal("1170"),
        )

        self.assertTrue(report["is_balanced"])


    def test_daily_journal_debits_and_credits_balance(self):

        report = self.report()

        self.assertEqual(
            report["total_debit"],
            Decimal("460"),
        )

        self.assertEqual(
            report["total_credit"],
            Decimal("460"),
        )

        self.assertEqual(
            report["difference"],
            Decimal("0"),
        )


    def test_daily_profit_and_loss(self):

        report = self.report()

        self.assertEqual(
            report["total_revenue"],
            Decimal("200"),
        )

        self.assertEqual(
            report["total_expenses"],
            Decimal("80"),
        )

        self.assertEqual(
            report["net_profit"],
            Decimal("120"),
        )


    def test_nested_cash_accounts_are_included(self):

        report = self.report()

        row = self.find_account(
            report,
            self.other_cash,
        )

        self.assertTrue(
            row["is_cash"],
        )

        self.assertEqual(
            row["closing_balance"],
            Decimal("30"),
        )


    def test_account_code_prefix_does_not_define_cash(self):

        unrelated_asset = self.create_account(
            "1100-FAKE",
            "asset",
            self.afn,
        )

        self.post(
            unrelated_asset,
            self.cash,
            "20",
            self.today,
        )

        report = self.report()

        row = self.find_account(
            report,
            unrelated_asset,
        )

        self.assertFalse(
            row["is_cash"],
        )

        self.assertEqual(
            report["closing_cash"],
            Decimal("1150"),
        )


    def test_internal_transfer_has_no_net_cash_effect(self):

        before = self.report()

        self.post(
            self.other_cash,
            self.cash,
            "100",
            self.today,
        )

        after = self.report()

        self.assertEqual(
            after["closing_cash"],
            before["closing_cash"],
        )

        self.assertEqual(
            after["net_cash_movement"],
            before["net_cash_movement"],
        )

        self.assertEqual(
            after["cash_debit"],
            before["cash_debit"] + Decimal("100"),
        )

        self.assertEqual(
            after["cash_credit"],
            before["cash_credit"] + Decimal("100"),
        )


    def test_individual_cash_account_balances(self):

        row = self.find_account(
            self.report(),
            self.cash,
        )

        self.assertEqual(
            row["opening_balance"],
            Decimal("1000"),
        )

        self.assertEqual(
            row["total_debit"],
            Decimal("300"),
        )

        self.assertEqual(
            row["total_credit"],
            Decimal("160"),
        )

        self.assertEqual(
            row["closing_balance"],
            Decimal("1140"),
        )


    def test_credit_normal_account_balances(self):

        row = self.find_account(
            self.report(),
            self.liability,
        )

        self.assertEqual(
            row["normal_balance"],
            "credit",
        )

        self.assertEqual(
            row["net_movement"],
            Decimal("100"),
        )

        self.assertEqual(
            row["closing_balance"],
            Decimal("100"),
        )


    def test_empty_day_preserves_opening_balances(self):

        report = self.report(
            report_date=self.yesterday,
        )

        self.assertEqual(
            report["opening_cash"],
            Decimal("1000"),
        )

        self.assertEqual(
            report["closing_cash"],
            Decimal("1000"),
        )

        self.assertEqual(
            report["cash_debit"],
            Decimal("0"),
        )

        self.assertEqual(
            report["cash_credit"],
            Decimal("0"),
        )

        self.assertEqual(
            report["movement_account_count"],
            0,
        )


    def test_historical_report_excludes_later_entries(self):

        report = self.report(
            report_date=self.older_date,
        )

        self.assertEqual(
            report["opening_cash"],
            Decimal("0"),
        )

        self.assertEqual(
            report["closing_cash"],
            Decimal("1000"),
        )

        self.assertEqual(
            report["total_revenue"],
            Decimal("0"),
        )

        self.assertEqual(
            report["total_expenses"],
            Decimal("0"),
        )


    def test_reversal_effective_date_is_preserved(self):

        original = self.post(
            self.cash,
            self.revenue,
            "40",
            self.yesterday,
        )

        reverse_journal_entry(
            user=self.owner,
            entry_id=original.pk,
            reason="Daily report historical reversal",
            reversal_date=self.today,
        )

        historical = self.report(
            report_date=self.yesterday,
        )

        current = self.report()

        self.assertEqual(
            historical["total_revenue"],
            Decimal("40"),
        )

        self.assertEqual(
            historical["closing_cash"],
            Decimal("1040"),
        )

        self.assertEqual(
            current["opening_cash"],
            Decimal("1040"),
        )

        self.assertEqual(
            current["net_profit"],
            Decimal("80"),
        )

        self.assertEqual(
            current["closing_cash"],
            Decimal("1170"),
        )


    def test_draft_entries_are_excluded(self):

        draft = JournalEntry.objects.create(
            entry_number="DAILY-DRAFT-001",
            entry_date=self.today,
            description="Unposted daily transaction",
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
            report["closing_cash"],
            Decimal("1170"),
        )

        self.assertEqual(
            report["total_debit"],
            Decimal("460"),
        )


    def test_currency_reports_remain_independent(self):

        result = get_daily_financial_report()

        reports = {
            row["currency"]: row
            for row in result["currencies"]
        }

        self.assertEqual(
            result["currency_count"],
            2,
        )

        self.assertEqual(
            reports["AFN"]["closing_cash"],
            Decimal("1170"),
        )

        self.assertEqual(
            reports["USD"]["closing_cash"],
            Decimal("50"),
        )

        self.assertNotIn(
            "closing_cash",
            result,
        )

        self.assertTrue(result["is_balanced"])


    def test_inactive_cash_accounts_remain_included(self):

        Account.objects.filter(
            pk=self.cash.pk,
        ).update(is_active=False)

        report = self.report()

        row = self.find_account(
            report,
            self.cash,
        )

        self.assertFalse(
            row["is_active"],
        )

        self.assertEqual(
            report["closing_cash"],
            Decimal("1170"),
        )


    def test_unused_accounts_are_optional(self):

        default = self.report()

        complete = self.report(
            include_empty=True,
        )

        default_ids = {
            row["account_id"]
            for row in default["accounts"]
        }

        complete_ids = {
            row["account_id"]
            for row in complete["accounts"]
        }

        self.assertNotIn(
            self.unused_cash.pk,
            default_ids,
        )

        self.assertIn(
            self.unused_cash.pk,
            complete_ids,
        )

        self.assertNotIn(
            self.cash_group.pk,
            complete_ids,
        )

        self.assertNotIn(
            self.nested_group.pk,
            complete_ids,
        )

        self.assertEqual(
            default["closing_cash"],
            complete["closing_cash"],
        )


    def test_exact_six_decimal_precision(self):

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
            report["closing_cash"],
            Decimal("50.000003"),
        )

        self.assertEqual(
            report["total_debit"],
            Decimal("50.000003"),
        )


    def test_invalid_report_parameters_are_rejected(self):

        with self.assertRaises(InvalidCurrencyError):

            self.report(
                currency_code="ZZZ",
            )

        with self.assertRaises(InvalidJournalEntryError):

            self.report(
                report_date="invalid",
            )

        with self.assertRaises(InvalidJournalEntryError):

            self.report(
                report_date=self.today + timedelta(days=1),
            )

        with self.assertRaises(InvalidJournalEntryError):

            self.report(
                include_empty="true",
            )


    def test_report_does_not_create_financial_records(self):

        entries = JournalEntry.objects.count()

        lines = JournalEntryLine.objects.count()

        get_daily_financial_report()

        self.report(
            include_empty=True,
        )

        self.assertEqual(
            JournalEntry.objects.count(),
            entries,
        )

        self.assertEqual(
            JournalEntryLine.objects.count(),
            lines,
        )
