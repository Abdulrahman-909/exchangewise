from datetime import timedelta, datetime
from decimal import Decimal

from django.urls import reverse
from django.utils import timezone

from apps.accounting import test_api as fixtures

from apps.accounting.models import (
    JournalEntry,
    JournalEntryLine,
)

from apps.accounting.services.posting import (
    post_journal_entry,
)

from apps.accounting.services.balances import (
    get_account_balance,
)

from apps.accounting.services.ledger import (
    get_account_statement,
)

from apps.accounting.services.exceptions import (
    AccountNotFoundError,
    InvalidAccountError,
    InvalidJournalEntryError,
)


class GeneralLedgerTests(
    fixtures.AccountingAPIFixtures
):

    @classmethod
    def setUpTestData(cls):

        super().setUpTestData()

        cls.today = timezone.localdate()

        cls.yesterday = (
            cls.today - timedelta(days=1)
        )

        cls.older_date = (
            cls.today - timedelta(days=2)
        )

        cls.opening_entry = cls.post_entry(

            reference="LEDGER-OPENING-001",

            amount="500.00",

            entry_date=cls.older_date,
        )

        cls.income_entry = cls.post_entry(

            reference="LEDGER-INCOME-001",

            amount="1000.00",

            entry_date=cls.today,
        )

        cls.expense_entry = cls.post_entry(

            reference="LEDGER-EXPENSE-001",

            amount="300.00",

            entry_date=cls.today,

            reverse_sides=True,
        )

        draft = JournalEntry.objects.create(

            entry_number="LEDGER-DRAFT-001",

            entry_date=cls.today,

            description="Unposted ledger test",

            source_type="manual",

            source_reference="LEDGER-DRAFT-001",

            status=JournalEntry.Status.DRAFT,

            created_by=cls.owner,
        )

        JournalEntryLine.objects.create(

            journal_entry=draft,

            account=cls.cash,

            line_number=1,

            debit=Decimal("9999.00"),

            credit=Decimal("0"),
        )

        JournalEntryLine.objects.create(

            journal_entry=draft,

            account=cls.capital,

            line_number=2,

            debit=Decimal("0"),

            credit=Decimal("9999.00"),
        )


    @classmethod
    def post_entry(
        cls,
        *,
        reference,
        amount,
        entry_date,
        reverse_sides=False,
    ):

        debit_account = cls.cash

        credit_account = cls.capital

        if reverse_sides:

            debit_account = cls.capital

            credit_account = cls.cash

        return post_journal_entry(

            user=cls.owner,

            entry_date=entry_date,

            description="General ledger test",

            source_type="manual",

            source_reference=reference,

            lines=[

                {

                    "account_id": debit_account.pk,

                    "debit": amount,

                    "credit": "0",
                },

                {

                    "account_id": credit_account.pk,

                    "debit": "0",

                    "credit": amount,
                },
            ],
        )


    def statement(self, **filters):

        return get_account_statement(

            account_id=filters.pop(
                "account_id",
                self.cash.pk,
            ),

            **filters,
        )


    def test_complete_statement_totals(self):

        result = self.statement()

        self.assertEqual(
            result["count"],
            3,
        )

        self.assertEqual(
            result["opening_balance"],
            Decimal("0"),
        )

        self.assertEqual(
            result["total_debit"],
            Decimal("1500"),
        )

        self.assertEqual(
            result["total_credit"],
            Decimal("300"),
        )

        self.assertEqual(
            result["closing_balance"],
            Decimal("1200"),
        )


    def test_running_balances_are_chronological(self):

        result = self.statement()

        self.assertEqual(

            [
                row["running_balance"]
                for row in result["results"]
            ],

            [
                Decimal("500"),
                Decimal("1500"),
                Decimal("1200"),
            ],
        )

        self.assertEqual(

            [
                row["journal_id"]
                for row in result["results"]
            ],

            [
                self.opening_entry.pk,
                self.income_entry.pk,
                self.expense_entry.pk,
            ],
        )


    def test_opening_balance_before_selected_period(self):

        result = self.statement(

            date_from=self.today,

            date_to=self.today,
        )

        self.assertEqual(
            result["opening_balance"],
            Decimal("500"),
        )

        self.assertEqual(
            result["opening_debit"],
            Decimal("500"),
        )

        self.assertEqual(
            result["opening_credit"],
            Decimal("0"),
        )

        self.assertEqual(
            result["total_debit"],
            Decimal("1000"),
        )

        self.assertEqual(
            result["total_credit"],
            Decimal("300"),
        )

        self.assertEqual(
            result["net_movement"],
            Decimal("700"),
        )

        self.assertEqual(
            result["closing_balance"],
            Decimal("1200"),
        )

        self.assertEqual(
            result["count"],
            2,
        )


    def test_date_to_excludes_later_transactions(self):

        result = self.statement(
            date_to=self.yesterday,
        )

        self.assertEqual(
            result["count"],
            1,
        )

        self.assertEqual(
            result["closing_balance"],
            Decimal("500"),
        )


    def test_empty_period_preserves_opening_balance(self):

        result = self.statement(

            date_from=self.yesterday,

            date_to=self.yesterday,
        )

        self.assertEqual(
            result["results"],
            [],
        )

        self.assertEqual(
            result["count"],
            0,
        )

        self.assertEqual(
            result["opening_balance"],
            Decimal("500"),
        )

        self.assertEqual(
            result["closing_balance"],
            Decimal("500"),
        )


    def test_empty_account_returns_zero_balances(self):

        result = self.statement(
            account_id=self.usd_cash.pk,
        )

        self.assertEqual(
            result["currency"],
            "USD",
        )

        self.assertEqual(
            result["count"],
            0,
        )

        self.assertEqual(
            result["opening_balance"],
            Decimal("0"),
        )

        self.assertEqual(
            result["closing_balance"],
            Decimal("0"),
        )

        self.assertEqual(
            result["total_pages"],
            1,
        )


    def test_credit_normal_account_balance(self):

        result = self.statement(
            account_id=self.capital.pk,
        )

        self.assertEqual(
            result["normal_balance"],
            "credit",
        )

        self.assertEqual(
            result["total_debit"],
            Decimal("300"),
        )

        self.assertEqual(
            result["total_credit"],
            Decimal("1500"),
        )

        self.assertEqual(
            result["closing_balance"],
            Decimal("1200"),
        )


    def test_draft_journals_are_excluded(self):

        result = self.statement()

        references = [

            row["source_reference"]

            for row in result["results"]
        ]

        self.assertNotIn(
            "LEDGER-DRAFT-001",
            references,
        )

        self.assertEqual(
            result["count"],
            3,
        )


    def test_page_two_preserves_running_balance(self):

        first = self.statement(

            date_from=self.today,

            page=1,

            page_size=1,
        )

        second = self.statement(

            date_from=self.today,

            page=2,

            page_size=1,
        )

        self.assertEqual(
            first["results"][0]["running_balance"],
            Decimal("1500"),
        )

        self.assertEqual(
            second["results"][0]["running_balance"],
            Decimal("1200"),
        )

        self.assertEqual(
            first["closing_balance"],
            second["closing_balance"],
        )

        self.assertEqual(
            second["total_pages"],
            2,
        )

        self.assertTrue(
            first["has_next"],
        )

        self.assertTrue(
            second["has_previous"],
        )

        self.assertFalse(
            second["has_next"],
        )


    def test_out_of_range_page_preserves_totals(self):

        result = self.statement(

            page=100,

            page_size=1,
        )

        self.assertEqual(
            result["results"],
            [],
        )

        self.assertEqual(
            result["count"],
            3,
        )

        self.assertEqual(
            result["closing_balance"],
            Decimal("1200"),
        )


    def test_reversed_original_and_reversal_are_included(self):

        url = reverse(

            "accounting:journal-reverse",

            kwargs={
                "pk": self.opening_entry.pk,
            },
        )

        response = self.client.post(

            url,

            {

                "reason": "General ledger reversal test",

                "reversal_date": self.today.isoformat(),
            },

            format="json",
        )

        self.assertEqual(
            response.status_code,
            201,
            response.data,
        )

        result = self.statement()

        self.assertEqual(
            result["count"],
            4,
        )

        self.assertEqual(
            result["total_credit"],
            Decimal("800"),
        )

        self.assertEqual(
            result["closing_balance"],
            Decimal("700"),
        )

        original_line = next(

            row for row in result["results"]

            if row["journal_id"] == self.opening_entry.pk
        )

        self.assertEqual(
            original_line["journal_status"],
            "reversed",
        )

        reversal_line = next(

            row for row in result["results"]

            if row["reversal_of_id"] == self.opening_entry.pk
        )

        self.assertEqual(
            reversal_line["credit"],
            Decimal("500"),
        )


    def test_historical_balance_before_reversal(self):

        response = self.client.post(

            reverse(

                "accounting:journal-reverse",

                kwargs={
                    "pk": self.opening_entry.pk,
                },
            ),

            {

                "reason": "Historical reversal test",

                "reversal_date": self.today.isoformat(),
            },

            format="json",
        )

        self.assertEqual(
            response.status_code,
            201,
            response.data,
        )

        result = self.statement(

            date_to=self.yesterday,
        )

        self.assertEqual(
            result["closing_balance"],
            Decimal("500"),
        )

        self.assertEqual(
            result["count"],
            1,
        )


    def test_statement_matches_existing_balance_service(self):

        result = self.statement()

        expected = get_account_balance(

            account_id=self.cash.pk,
        )

        self.assertEqual(
            result["closing_balance"],
            expected,
        )


    def test_inactive_postable_accounts_remain_accessible(self):

        result = self.statement(

            account_id=self.inactive_account.pk,
        )

        self.assertEqual(
            result["account_id"],
            self.inactive_account.pk,
        )


    def test_nonpostable_account_is_rejected(self):

        with self.assertRaises(InvalidAccountError):

            self.statement(

                account_id=self.group_account.pk,
            )


    def test_missing_account_is_rejected(self):

        with self.assertRaises(AccountNotFoundError):

            self.statement(
                account_id=999999999,
            )


    def test_invalid_account_ids_are_rejected(self):

        for value in (0, -1, True, "1", None):

            with self.subTest(account_id=value):

                with self.assertRaises(InvalidAccountError):

                    self.statement(
                        account_id=value,
                    )


    def test_invalid_date_range_is_rejected(self):

        with self.assertRaises(InvalidJournalEntryError):

            self.statement(

                date_from=self.today,

                date_to=self.yesterday,
            )


    def test_invalid_date_types_are_rejected(self):

        for value in (

            "invalid-date",

            datetime.now(),

            123,

        ):

            with self.subTest(value=value):

                with self.assertRaises(InvalidJournalEntryError):

                    self.statement(
                        date_from=value,
                    )


    def test_invalid_pagination_is_rejected(self):

        for page in (0, -1, True, "1", 1.5):

            with self.subTest(page=page):

                with self.assertRaises(InvalidJournalEntryError):

                    self.statement(
                        page=page,
                    )

        for size in (0, -1, True, "25", 101):

            with self.subTest(page_size=size):

                with self.assertRaises(InvalidJournalEntryError):

                    self.statement(
                        page_size=size,
                    )


    def test_decimal_precision_is_preserved(self):

        self.post_entry(

            reference="LEDGER-PRECISION-001",

            amount="0.01",

            entry_date=self.today,
        )

        result = self.statement()

        self.assertEqual(
            result["closing_balance"],
            Decimal("1200.01"),
        )


    def test_statement_does_not_modify_financial_records(self):

        before_entries = JournalEntry.objects.count()

        before_lines = JournalEntryLine.objects.count()

        self.statement()

        self.statement(
            page_size=1,
        )

        self.assertEqual(
            JournalEntry.objects.count(),
            before_entries,
        )

        self.assertEqual(
            JournalEntryLine.objects.count(),
            before_lines,
        )
