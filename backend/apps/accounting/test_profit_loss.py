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

from apps.accounting.services.posting import post_journal_entry
from apps.accounting.services.reversal import reverse_journal_entry
from apps.accounting.services.profit_loss import get_profit_and_loss

from apps.accounting.services.exceptions import (
    InvalidCurrencyError,
    InvalidJournalEntryError,
)


class ProfitAndLossTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.owner = get_user_model().objects.create_user(
            username="profit_loss_owner",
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

        cls.empty_expense = cls.create_account(
            "5200-AFN",
            "expense",
            cls.afn,
        )

        cls.liability = cls.create_account(
            "2100-AFN",
            "liability",
            cls.afn,
        )

        cls.receivable = cls.create_account(
            "1300-AFN",
            "asset",
            cls.afn,
        )

        cls.usd_cash = cls.create_account(
            "1100-USD",
            "asset",
            cls.usd,
        )

        cls.usd_revenue = cls.create_account(
            "4100-USD",
            "revenue",
            cls.usd,
        )

        cls.post(
            cls.cash,
            cls.capital,
            "1000",
            cls.older_date,
        )

        cls.post(
            cls.cash,
            cls.revenue,
            "60",
            cls.older_date,
        )

        cls.previous_income = cls.post(
            cls.cash,
            cls.revenue,
            "40",
            cls.yesterday,
        )

        cls.post(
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
            cls.usd_revenue,
            "5.010000",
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
            description="Profit and loss test transaction",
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
            "date_from": self.today,
            "date_to": self.today,
        }

        parameters.update(filters)

        return get_profit_and_loss(
            **parameters,
        )["currencies"][0]


    def test_profitable_period(self):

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

        self.assertEqual(
            report["result"],
            "profit",
        )


    def test_loss_period(self):

        self.post(
            self.expense,
            self.cash,
            "500",
            self.today,
        )

        report = self.report()

        self.assertEqual(
            report["total_expenses"],
            Decimal("580"),
        )

        self.assertEqual(
            report["net_profit"],
            Decimal("-380"),
        )

        self.assertEqual(
            report["result"],
            "loss",
        )


    def test_break_even_period(self):

        self.post(
            self.expense,
            self.cash,
            "120",
            self.today,
        )

        report = self.report()

        self.assertEqual(
            report["net_profit"],
            Decimal("0"),
        )

        self.assertEqual(
            report["result"],
            "break_even",
        )


    def test_date_range_is_inclusive(self):

        report = self.report(
            date_from=self.yesterday,
            date_to=self.today,
        )

        self.assertEqual(
            report["total_revenue"],
            Decimal("240"),
        )

        self.assertEqual(
            report["total_expenses"],
            Decimal("80"),
        )

        self.assertEqual(
            report["net_profit"],
            Decimal("160"),
        )


    def test_end_date_excludes_later_transactions(self):

        report = self.report(
            date_from=self.yesterday,
            date_to=self.yesterday,
        )

        self.assertEqual(
            report["total_revenue"],
            Decimal("40"),
        )

        self.assertEqual(
            report["total_expenses"],
            Decimal("0"),
        )


    def test_balance_sheet_movements_do_not_change_profit(self):

        self.post(
            self.cash,
            self.capital,
            "500",
            self.today,
        )

        self.post(
            self.cash,
            self.liability,
            "300",
            self.today,
        )

        self.post(
            self.receivable,
            self.cash,
            "100",
            self.today,
        )

        report = self.report()

        self.assertEqual(
            report["net_profit"],
            Decimal("120"),
        )

        self.assertEqual(
            report["revenue_account_count"],
            1,
        )

        self.assertEqual(
            report["expense_account_count"],
            1,
        )


    def test_currencies_are_not_combined(self):

        result = get_profit_and_loss(
            date_from=self.today,
            date_to=self.today,
        )

        reports = {
            row["currency"]: row
            for row in result["currencies"]
        }

        self.assertEqual(
            result["currency_count"],
            2,
        )

        self.assertEqual(
            reports["AFN"]["net_profit"],
            Decimal("120"),
        )

        self.assertEqual(
            reports["USD"]["net_profit"],
            Decimal("5.010000"),
        )

        self.assertNotIn(
            "net_profit",
            result,
        )


    def test_income_reversal_respects_effective_date(self):

        reverse_journal_entry(
            user=self.owner,
            entry_id=self.previous_income.pk,
            reason="Income reversal test",
            reversal_date=self.today,
        )

        historical = self.report(
            date_from=self.yesterday,
            date_to=self.yesterday,
        )

        current = self.report()

        self.assertEqual(
            historical["total_revenue"],
            Decimal("40"),
        )

        self.assertEqual(
            current["total_revenue"],
            Decimal("160"),
        )

        self.assertEqual(
            current["net_profit"],
            Decimal("80"),
        )


    def test_expense_reversal_reduces_current_expenses(self):

        original = self.post(
            self.expense,
            self.cash,
            "30",
            self.yesterday,
        )

        reverse_journal_entry(
            user=self.owner,
            entry_id=original.pk,
            reason="Expense reversal test",
            reversal_date=self.today,
        )

        report = self.report()

        self.assertEqual(
            report["total_expenses"],
            Decimal("50"),
        )

        self.assertEqual(
            report["net_profit"],
            Decimal("150"),
        )


    def test_draft_entries_are_excluded(self):

        draft = JournalEntry.objects.create(
            entry_number="PROFIT-DRAFT-001",
            entry_date=self.today,
            description="Unposted revenue",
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
            account=self.revenue,
            line_number=2,
            debit=Decimal("0"),
            credit=Decimal("9999"),
        )

        report = self.report()

        self.assertEqual(
            report["total_revenue"],
            Decimal("200"),
        )


    def test_inactive_accounts_remain_included(self):

        Account.objects.filter(
            pk=self.revenue.pk,
        ).update(is_active=False)

        report = self.report()

        self.assertEqual(
            report["total_revenue"],
            Decimal("200"),
        )

        self.assertFalse(
            report["revenue_accounts"][0]["is_active"],
        )


    def test_inactive_currency_remains_available(self):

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
            report["net_profit"],
            Decimal("5.010000"),
        )


    def test_unused_accounts_are_optional(self):

        default = self.report()

        complete = self.report(
            include_empty=True,
        )

        self.assertEqual(
            default["expense_account_count"],
            1,
        )

        self.assertEqual(
            complete["expense_account_count"],
            2,
        )

        self.assertEqual(
            default["net_profit"],
            complete["net_profit"],
        )


    def test_empty_period_returns_zero(self):

        empty_date = (
            self.older_date - timedelta(days=1)
        )

        report = self.report(
            date_from=empty_date,
            date_to=empty_date,
        )

        self.assertEqual(
            report["revenue_accounts"],
            [],
        )

        self.assertEqual(
            report["expense_accounts"],
            [],
        )

        self.assertEqual(
            report["net_profit"],
            Decimal("0"),
        )

        self.assertEqual(
            report["result"],
            "break_even",
        )


    def test_exact_decimal_precision(self):

        self.post(
            self.usd_cash,
            self.usd_revenue,
            "0.000001",
            self.today,
        )

        self.post(
            self.usd_cash,
            self.usd_revenue,
            "0.000002",
            self.today,
        )

        report = self.report(
            currency_code="USD",
        )

        self.assertEqual(
            report["net_profit"],
            Decimal("5.010003"),
        )


    def test_invalid_report_period_rejected(self):

        invalid_periods = [
            {
                "date_from": None,
            },
            {
                "date_from": "invalid",
            },
            {
                "date_from": datetime.now(),
            },
            {
                "date_from": self.today,
                "date_to": self.yesterday,
            },
            {
                "date_from": self.today,
                "date_to": self.today + timedelta(days=1),
            },
        ]

        for filters in invalid_periods:

            with self.subTest(filters=filters):

                with self.assertRaises(
                    InvalidJournalEntryError,
                ):

                    self.report(**filters)


    def test_invalid_filters_rejected(self):

        for value in ("ZZZ", "afn", "", True):

            with self.subTest(currency=value):

                with self.assertRaises(
                    InvalidCurrencyError,
                ):

                    self.report(
                        currency_code=value,
                    )

        for value in (None, "true", 1, 0):

            with self.subTest(include_empty=value):

                with self.assertRaises(
                    InvalidJournalEntryError,
                ):

                    self.report(
                        include_empty=value,
                    )


    def test_report_does_not_create_accounting_records(self):

        entry_count = JournalEntry.objects.count()

        line_count = JournalEntryLine.objects.count()

        self.report()

        self.report(
            include_empty=True,
        )

        self.assertEqual(
            JournalEntry.objects.count(),
            entry_count,
        )

        self.assertEqual(
            JournalEntryLine.objects.count(),
            line_count,
        )
