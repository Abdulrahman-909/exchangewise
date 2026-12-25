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

from apps.accounting.services.posting import (
    post_journal_entry,
)

from apps.accounting.services.reversal import (
    reverse_journal_entry,
)

from apps.currencies.models import Currency

from apps.dashboard.services import (
    get_financial_summary,
    get_exchange_activity,
    get_remittance_activity,
    get_treasury_summary,
    get_customer_summary,
    get_partner_summary,
    get_recent_exchange_activity,
    get_recent_remittance_activity,
    get_recent_treasury_activity,
    get_financial_trend,
)


User = get_user_model()


class DashboardServiceTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.today = timezone.localdate()

        cls.yesterday = cls.today - timedelta(days=1)

        cls.owner = User.objects.create_user(
            username="dashboard_owner",
            role="owner",
        )

        cls.afn = Currency.objects.create(
            code="AFN",
            name_en="Afghan Afghani",
            name_fa="Afghani",
            decimal_places=2,
        )

        cls.usd = Currency.objects.create(
            code="USD",
            name_en="US Dollar",
            name_fa="Dollar",
            decimal_places=2,
        )

        cls.cash_group = Account.objects.create(
            code="1100",
            name_en="Cash",
            name_fa="Cash",
            account_type=Account.AccountType.ASSET,
            is_postable=False,
        )

        def make_account(code, kind, currency, parent=None):

            return Account.objects.create(
                code=code,
                name_en=code,
                name_fa=code,
                account_type=kind,
                currency=currency,
                parent=parent,
                is_postable=True,
            )

        cls.afn_cash = make_account(
            "1100-AFN",
            Account.AccountType.ASSET,
            cls.afn,
            cls.cash_group,
        )

        cls.usd_cash = make_account(
            "1100-USD",
            Account.AccountType.ASSET,
            cls.usd,
            cls.cash_group,
        )

        cls.afn_capital = make_account(
            "3100-AFN",
            Account.AccountType.EQUITY,
            cls.afn,
        )

        cls.afn_revenue = make_account(
            "4100-AFN",
            Account.AccountType.REVENUE,
            cls.afn,
        )

        cls.afn_expense = make_account(
            "5100-AFN",
            Account.AccountType.EXPENSE,
            cls.afn,
        )

        cls.usd_revenue = make_account(
            "4100-USD",
            Account.AccountType.REVENUE,
            cls.usd,
        )

    def post(
        self,
        debit_account,
        credit_account,
        amount,
        entry_date=None,
    ):

        return post_journal_entry(
            user=self.owner,
            description="Dashboard test posting",
            entry_date=entry_date or self.today,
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

    def summary(self, currency="AFN", business_date=None):

        result = get_financial_summary(
            business_date=business_date or self.today,
        )

        return next(
            row
            for row in result["currencies"]
            if row["currency"] == currency
        )

    def trend(self, currency="AFN"):

        result = get_financial_trend(
            business_date=self.today,
        )

        return next(
            row["days"]
            for row in result["currencies"]
            if row["currency"] == currency
        )

    def test_empty_financial_summary(self):

        result = self.summary()

        self.assertEqual(result["closing_cash"], Decimal("0"))
        self.assertEqual(result["net_profit"], Decimal("0"))
        self.assertTrue(result["is_balanced"])

    def test_all_currencies_remain_separate(self):

        self.post(
            self.afn_cash,
            self.afn_revenue,
            "1500",
        )

        self.post(
            self.usd_cash,
            self.usd_revenue,
            "25",
        )

        self.assertEqual(
            self.summary("AFN")["total_revenue"],
            Decimal("1500"),
        )

        self.assertEqual(
            self.summary("USD")["total_revenue"],
            Decimal("25"),
        )

    def test_opening_cash_balance(self):

        self.post(
            self.afn_cash,
            self.afn_capital,
            "1000",
            self.yesterday,
        )

        result = self.summary()

        self.assertEqual(
            result["opening_cash"],
            Decimal("1000"),
        )

        self.assertEqual(
            result["closing_cash"],
            Decimal("1000"),
        )

        self.assertEqual(
            result["total_revenue"],
            Decimal("0"),
        )

    def test_daily_cash_movements(self):

        self.post(
            self.afn_cash,
            self.afn_revenue,
            "500",
        )

        self.post(
            self.afn_expense,
            self.afn_cash,
            "125",
        )

        result = self.summary()

        self.assertEqual(result["cash_debit"], Decimal("500"))
        self.assertEqual(result["cash_credit"], Decimal("125"))
        self.assertEqual(result["net_cash_movement"], Decimal("375"))
        self.assertEqual(result["closing_cash"], Decimal("375"))

    def test_daily_profit_calculation(self):

        self.post(
            self.afn_cash,
            self.afn_revenue,
            "500.75",
        )

        self.post(
            self.afn_expense,
            self.afn_cash,
            "125.25",
        )

        result = self.summary()

        self.assertEqual(result["total_revenue"], Decimal("500.75"))
        self.assertEqual(result["total_expenses"], Decimal("125.25"))
        self.assertEqual(result["net_profit"], Decimal("375.50"))

    def test_daily_loss(self):

        self.post(
            self.afn_expense,
            self.afn_cash,
            "50",
        )

        self.assertEqual(
            self.summary()["net_profit"],
            Decimal("-50"),
        )

    def test_historical_summary_excludes_later_entries(self):

        self.post(
            self.afn_cash,
            self.afn_revenue,
            "150",
            self.yesterday,
        )

        self.post(
            self.afn_cash,
            self.afn_revenue,
            "200",
        )

        result = self.summary(
            business_date=self.yesterday,
        )

        self.assertEqual(result["total_revenue"], Decimal("150"))
        self.assertEqual(result["closing_cash"], Decimal("150"))

    def test_draft_entries_are_excluded(self):

        entry = JournalEntry.objects.create(
            entry_number="DASHBOARD-DRAFT-001",
            entry_date=self.today,
            description="Unposted dashboard entry",
            source_type=JournalEntry.SourceType.MANUAL,
            status=JournalEntry.Status.DRAFT,
            created_by=self.owner,
        )

        JournalEntryLine.objects.create(
            journal_entry=entry,
            account=self.afn_cash,
            line_number=1,
            debit=Decimal("900"),
            credit=Decimal("0"),
        )

        JournalEntryLine.objects.create(
            journal_entry=entry,
            account=self.afn_revenue,
            line_number=2,
            debit=Decimal("0"),
            credit=Decimal("900"),
        )

        self.assertEqual(
            self.summary()["total_revenue"],
            Decimal("0"),
        )

        self.assertEqual(
            self.trend()[-1]["total_revenue"],
            Decimal("0"),
        )

    def test_same_day_reversal(self):

        entry = self.post(
            self.afn_cash,
            self.afn_revenue,
            "200",
        )

        reverse_journal_entry(
            user=self.owner,
            entry_id=entry.pk,
            reason="Dashboard reversal test",
            reversal_date=self.today,
        )

        self.assertEqual(
            self.summary()["net_profit"],
            Decimal("0"),
        )

        self.assertEqual(
            self.trend()[-1]["net_profit"],
            Decimal("0"),
        )

    def test_cross_date_reversal_preserves_history(self):

        entry = self.post(
            self.afn_cash,
            self.afn_revenue,
            "200",
            self.yesterday,
        )

        reverse_journal_entry(
            user=self.owner,
            entry_id=entry.pk,
            reason="Dashboard historical reversal",
            reversal_date=self.today,
        )

        days = self.trend()

        self.assertEqual(
            days[-2]["total_revenue"],
            Decimal("200"),
        )

        self.assertEqual(
            days[-1]["total_revenue"],
            Decimal("-200"),
        )

    def test_trend_contains_seven_consecutive_dates(self):

        days = self.trend()

        self.assertEqual(len(days), 7)

        self.assertEqual(
            [day["date"] for day in days],
            [
                self.today - timedelta(days=offset)
                for offset in range(6, -1, -1)
            ],
        )

    def test_empty_trend_days_contain_zero_values(self):

        for day in self.trend():

            self.assertEqual(day["total_revenue"], Decimal("0"))
            self.assertEqual(day["total_expenses"], Decimal("0"))
            self.assertEqual(day["net_profit"], Decimal("0"))

    def test_trend_excludes_older_entries(self):

        self.post(
            self.afn_cash,
            self.afn_revenue,
            "900",
            self.today - timedelta(days=7),
        )

        for day in self.trend():

            self.assertEqual(
                day["total_revenue"],
                Decimal("0"),
            )

    def test_trend_includes_first_and_last_date(self):

        self.post(
            self.afn_cash,
            self.afn_revenue,
            "100",
            self.today - timedelta(days=6),
        )

        self.post(
            self.afn_cash,
            self.afn_revenue,
            "200",
        )

        days = self.trend()

        self.assertEqual(days[0]["net_profit"], Decimal("100"))
        self.assertEqual(days[-1]["net_profit"], Decimal("200"))

    def test_trend_matches_daily_financial_summary(self):

        self.post(
            self.afn_cash,
            self.afn_revenue,
            "500",
        )

        self.post(
            self.afn_expense,
            self.afn_cash,
            "120",
        )

        summary = self.summary()

        trend = self.trend()[-1]

        for field in (
            "total_revenue",
            "total_expenses",
            "net_profit",
        ):

            self.assertEqual(
                summary[field],
                trend[field],
            )

    def test_empty_exchange_activity(self):

        result = get_exchange_activity(
            business_date=self.today,
        )

        self.assertEqual(result["transaction_count"], 0)
        self.assertEqual(result["buy_count"], 0)
        self.assertEqual(result["sell_count"], 0)
        self.assertEqual(result["currency_pairs"], [])

    def test_empty_remittance_activity(self):

        result = get_remittance_activity(
            business_date=self.today,
        )

        self.assertEqual(result["daily_registration_count"], 0)
        self.assertEqual(result["outstanding_count"], 0)
        self.assertEqual(result["daily_activity"], [])
        self.assertEqual(result["outstanding"], [])

    def test_empty_treasury_summary(self):

        result = get_treasury_summary(
            business_date=self.today,
        )

        self.assertEqual(result["open_session_count"], 0)
        self.assertEqual(result["today_open_session_count"], 0)
        self.assertEqual(result["today_closed_session_count"], 0)
        self.assertEqual(result["earlier_open_session_count"], 0)
        self.assertEqual(result["currencies"], [])

    def test_empty_customer_summary(self):

        result = get_customer_summary(
            business_date=self.today,
        )

        self.assertEqual(result["currency_count"], 0)
        self.assertEqual(result["currencies"], [])

    def test_empty_partner_summary(self):

        result = get_partner_summary(
            business_date=self.today,
        )

        self.assertEqual(result["currency_count"], 0)
        self.assertEqual(result["currencies"], [])

    def test_empty_recent_activity(self):

        for service in (
            get_recent_exchange_activity,
            get_recent_remittance_activity,
            get_recent_treasury_activity,
        ):

            with self.subTest(service=service.__name__):

                self.assertEqual(
                    service(business_date=self.today),
                    [],
                )

    def test_dashboard_services_do_not_modify_ledger(self):

        self.post(
            self.afn_cash,
            self.afn_revenue,
            "500",
        )

        entries = list(
            JournalEntry.objects.order_by("id").values()
        )

        lines = list(
            JournalEntryLine.objects.order_by("id").values()
        )

        for service in (
            get_financial_summary,
            get_exchange_activity,
            get_remittance_activity,
            get_treasury_summary,
            get_customer_summary,
            get_partner_summary,
            get_recent_exchange_activity,
            get_recent_remittance_activity,
            get_recent_treasury_activity,
            get_financial_trend,
        ):

            service(business_date=self.today)

        self.assertEqual(
            list(JournalEntry.objects.order_by("id").values()),
            entries,
        )

        self.assertEqual(
            list(JournalEntryLine.objects.order_by("id").values()),
            lines,
        )
