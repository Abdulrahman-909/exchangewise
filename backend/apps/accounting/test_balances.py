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

from apps.accounting.services.balances import (
    get_account_balance,
    get_account_balance_by_code,
    get_account_totals,
    get_all_account_balances,
)

from apps.accounting.services.exceptions import (
    InvalidAccountError,
    InvalidJournalEntryError,
)

from apps.accounting.services.posting import (
    post_journal_entry,
)


User = get_user_model()


class AccountBalanceTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.owner = User.objects.create_user(
            username="balance_owner",
            role="owner",
        )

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

        def create_account(code, account_type, currency):

            return Account.objects.create(
                code=code,
                name_en=code,
                name_fa=code,
                account_type=account_type,
                currency=currency,
                is_postable=True,
            )

        cls.cash = create_account(
            "1100-AFN",
            Account.AccountType.ASSET,
            cls.afn,
        )

        cls.capital = create_account(
            "3100-AFN",
            Account.AccountType.EQUITY,
            cls.afn,
        )

        cls.liability = create_account(
            "2100-AFN",
            Account.AccountType.LIABILITY,
            cls.afn,
        )

        cls.revenue = create_account(
            "4100-AFN",
            Account.AccountType.REVENUE,
            cls.afn,
        )

        cls.expense = create_account(
            "5100-AFN",
            Account.AccountType.EXPENSE,
            cls.afn,
        )

        cls.usd_cash = create_account(
            "1100-USD",
            Account.AccountType.ASSET,
            cls.usd,
        )

        cls.usd_capital = create_account(
            "3100-USD",
            Account.AccountType.EQUITY,
            cls.usd,
        )

        cls.parent = Account.objects.create(
            code="1000",
            name_en="Assets",
            name_fa="Assets",
            account_type=Account.AccountType.ASSET,
            is_postable=False,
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
            description="Balance test transaction",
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

    def balance(self, account, as_of=None):

        return get_account_balance(
            account_id=account.pk,
            as_of=as_of,
        )

    def test_empty_account_balance(self):

        self.assertEqual(
            self.balance(self.cash),
            Decimal("0"),
        )

    def test_asset_balance(self):

        self.post(
            self.cash,
            self.capital,
            "500000",
        )

        self.assertEqual(
            self.balance(self.cash),
            Decimal("500000"),
        )

    def test_equity_balance(self):

        self.post(
            self.cash,
            self.capital,
            "500000",
        )

        self.assertEqual(
            self.balance(self.capital),
            Decimal("500000"),
        )

    def test_liability_balance(self):

        self.post(
            self.cash,
            self.liability,
            "100000",
        )

        self.assertEqual(
            self.balance(self.liability),
            Decimal("100000"),
        )

    def test_revenue_balance(self):

        self.post(
            self.cash,
            self.revenue,
            "5000",
        )

        self.assertEqual(
            self.balance(self.revenue),
            Decimal("5000"),
        )

    def test_expense_balance(self):

        self.post(
            self.expense,
            self.cash,
            "2000",
        )

        self.assertEqual(
            self.balance(self.expense),
            Decimal("2000"),
        )

    def test_debit_credit_totals(self):

        self.post(
            self.cash,
            self.capital,
            "500000",
        )

        self.post(
            self.expense,
            self.cash,
            "5000",
        )

        totals = get_account_totals(
            account_id=self.cash.pk
        )

        self.assertEqual(
            totals["total_debit"],
            Decimal("500000"),
        )

        self.assertEqual(
            totals["total_credit"],
            Decimal("5000"),
        )

        self.assertEqual(
            totals["balance"],
            Decimal("495000"),
        )

    def test_multiple_transactions(self):

        self.post(
            self.cash,
            self.capital,
            "500000",
        )

        self.post(
            self.cash,
            self.revenue,
            "100000",
        )

        self.post(
            self.expense,
            self.cash,
            "200000",
        )

        self.post(
            self.expense,
            self.cash,
            "5000",
        )

        self.assertEqual(
            self.balance(self.cash),
            Decimal("395000"),
        )

    def test_negative_balance(self):

        self.post(
            self.expense,
            self.cash,
            "1000",
        )

        self.assertEqual(
            self.balance(self.cash),
            Decimal("-1000"),
        )

    def test_historical_balance(self):

        today = timezone.localdate()
        yesterday = today - timedelta(days=1)

        self.post(
            self.cash,
            self.capital,
            "500000",
            entry_date=yesterday,
        )

        self.post(
            self.expense,
            self.cash,
            "100000",
            entry_date=today,
        )

        self.assertEqual(
            self.balance(
                self.cash,
                as_of=yesterday,
            ),
            Decimal("500000"),
        )

        self.assertEqual(
            self.balance(
                self.cash,
                as_of=today,
            ),
            Decimal("400000"),
        )

    def test_draft_entries_are_excluded(self):

        entry = JournalEntry.objects.create(
            entry_number="JE-DRAFT-001",
            entry_date=timezone.localdate(),
            description="Draft transaction",
            created_by=self.owner,
            status=JournalEntry.Status.DRAFT,
        )

        JournalEntryLine.objects.create(
            journal_entry=entry,
            account=self.cash,
            line_number=1,
            debit=Decimal("100000"),
            credit=Decimal("0"),
        )

        JournalEntryLine.objects.create(
            journal_entry=entry,
            account=self.capital,
            line_number=2,
            debit=Decimal("0"),
            credit=Decimal("100000"),
        )

        self.assertEqual(
            self.balance(self.cash),
            Decimal("0"),
        )

    def test_reversed_original_remains_in_ledger(self):

        from apps.accounting.services.reversal import (
            reverse_journal_entry,
        )

        today = timezone.localdate()
        yesterday = today - timedelta(days=1)

        entry = self.post(
            self.cash,
            self.capital,
            "100000",
            entry_date=yesterday,
        )

        reverse_journal_entry(
            user=self.owner,
            entry_id=entry.pk,
            reason="Balance test reversal",
            reversal_date=today,
        )

        entry.refresh_from_db()

        self.assertEqual(
            entry.status,
            JournalEntry.Status.REVERSED,
        )

        self.assertEqual(
            self.balance(
                self.cash,
                as_of=yesterday,
            ),
            Decimal("100000"),
        )

        self.assertEqual(
            self.balance(self.cash),
            Decimal("0"),
        )

    def test_reversal_offsets_original_balance(self):

        today = timezone.localdate()
        yesterday = today - timedelta(days=1)

        original = self.post(
            self.cash,
            self.capital,
            "100000",
            entry_date=yesterday,
        )

        from apps.accounting.services.reversal import (
            reverse_journal_entry,
        )

        reverse_journal_entry(
            user=self.owner,
            entry_id=original.pk,
            reason="Reversal test fixture",
            reversal_date=today,
        )

        self.assertEqual(
            self.balance(self.cash),
            Decimal("0"),
        )

        self.assertEqual(
            self.balance(self.capital),
            Decimal("0"),
        )

        self.assertEqual(
            self.balance(
                self.cash,
                as_of=yesterday,
            ),
            Decimal("100000"),
        )

    def test_currency_balances_are_independent(self):

        self.post(
            self.cash,
            self.capital,
            "500000",
        )

        self.post(
            self.usd_cash,
            self.usd_capital,
            "1000",
        )

        self.assertEqual(
            self.balance(self.cash),
            Decimal("500000"),
        )

        self.assertEqual(
            self.balance(self.usd_cash),
            Decimal("1000"),
        )

    def test_balance_by_account_code(self):

        self.post(
            self.cash,
            self.capital,
            "500000",
        )

        balance = get_account_balance_by_code(
            account_code="1100-AFN"
        )

        self.assertEqual(
            balance,
            Decimal("500000"),
        )

    def test_missing_account_rejected(self):

        missing_id = (
            Account.objects.order_by("-pk").first().pk
            + 1
        )

        with self.assertRaises(InvalidAccountError):

            get_account_balance(
                account_id=missing_id
            )

    def test_invalid_account_id_rejected(self):

        for value in (None, True, -1, 0, "1"):

            with self.subTest(value=value):

                with self.assertRaises(
                    InvalidAccountError
                ):

                    get_account_balance(
                        account_id=value
                    )

    def test_non_postable_account_rejected(self):

        with self.assertRaises(InvalidAccountError):

            self.balance(self.parent)

    def test_inactive_account_balance_is_available(self):

        self.post(
            self.cash,
            self.capital,
            "500000",
        )

        Account.objects.filter(
            pk=self.cash.pk
        ).update(is_active=False)

        self.assertEqual(
            self.balance(self.cash),
            Decimal("500000"),
        )

    def test_inactive_accounts_excluded_by_default(self):

        Account.objects.filter(
            pk=self.cash.pk
        ).update(is_active=False)

        balances = get_all_account_balances()

        account_ids = {
            item["account_id"]
            for item in balances
        }

        self.assertNotIn(
            self.cash.pk,
            account_ids,
        )

        self.assertNotIn(
            self.parent.pk,
            account_ids,
        )

        self.assertEqual(len(balances), 6)

    def test_include_inactive_accounts(self):

        Account.objects.filter(
            pk=self.cash.pk
        ).update(is_active=False)

        balances = get_all_account_balances(
            include_inactive=True
        )

        account_ids = {
            item["account_id"]
            for item in balances
        }

        self.assertIn(
            self.cash.pk,
            account_ids,
        )

        self.assertEqual(len(balances), 7)

    def test_currency_filter(self):

        balances = get_all_account_balances(
            currency_code="USD"
        )

        self.assertEqual(len(balances), 2)

        self.assertTrue(
            all(
                item["currency"] == "USD"
                for item in balances
            )
        )

    def test_invalid_balance_date_rejected(self):

        with self.assertRaises(
            InvalidJournalEntryError
        ):

            self.balance(
                self.cash,
                as_of="2026-12-01",
            )

    def test_grouped_and_individual_balances_match(self):

        self.post(
            self.cash,
            self.capital,
            "500000",
        )

        self.post(
            self.expense,
            self.cash,
            "5000",
        )

        self.post(
            self.usd_cash,
            self.usd_capital,
            "1000",
        )

        balances = get_all_account_balances()

        for item in balances:

            with self.subTest(
                account=item["account_code"]
            ):

                individual = get_account_balance(
                    account_id=item["account_id"]
                )

                self.assertEqual(
                    item["balance"],
                    individual,
                )

    def test_decimal_precision_is_preserved(self):

        self.post(
            self.cash,
            self.capital,
            "0.10",
        )

        self.post(
            self.cash,
            self.revenue,
            "0.20",
        )

        self.post(
            self.expense,
            self.cash,
            "0.01",
        )

        self.assertEqual(
            self.balance(self.cash),
            Decimal("0.29"),
        )


    def test_large_aggregate_balance(self):

        for _ in range(3):

            self.post(
                self.cash,
                self.capital,
                "999999999999999999.99",
            )

        totals = get_account_totals(
            account_id=self.cash.pk,
        )

        self.assertEqual(
            totals["total_debit"],
            Decimal("2999999999999999999.97"),
        )

        self.assertEqual(
            totals["balance"],
            Decimal("2999999999999999999.97"),
        )

    def test_large_balance_preserves_small_fraction(self):

        self.post(
            self.cash,
            self.capital,
            "999999999999999999.99",
        )

        self.post(
            self.cash,
            self.revenue,
            "0.02",
        )

        self.post(
            self.expense,
            self.cash,
            "0.01",
        )

        self.assertEqual(
            self.balance(self.cash),
            Decimal("1000000000000000000.00"),
        )

    def test_large_negative_balance(self):

        for _ in range(2):

            self.post(
                self.expense,
                self.cash,
                "999999999999999999.99",
            )

        self.assertEqual(
            self.balance(self.cash),
            Decimal("-1999999999999999999.98"),
        )

    def test_balance_independent_of_decimal_context(self):

        from decimal import localcontext

        self.post(
            self.cash,
            self.capital,
            "999999999999999999.99",
        )

        self.post(
            self.expense,
            self.cash,
            "0.01",
        )

        expected = Decimal("999999999999999999.98")

        with localcontext() as context:

            context.prec = 6

            individual = self.balance(self.cash)

            grouped = get_all_account_balances(
                currency_code="AFN",
            )

            cash_balance = next(
                item["balance"]
                for item in grouped
                if item["account_id"] == self.cash.pk
            )

        self.assertEqual(individual, expected)
        self.assertEqual(cash_balance, expected)


    def test_account_totals_use_single_query(self):

        self.post(
            self.cash,
            self.capital,
            "500000.25",
        )

        with self.assertNumQueries(1):

            totals = get_account_totals(
                account_id=self.cash.pk,
            )

        self.assertEqual(
            totals["balance"],
            Decimal("500000.25"),
        )

    def test_balance_by_code_uses_single_query(self):

        self.post(
            self.cash,
            self.capital,
            "250000.75",
        )

        with self.assertNumQueries(1):

            balance = get_account_balance_by_code(
                account_code=self.cash.code,
            )

        self.assertEqual(
            balance,
            Decimal("250000.75"),
        )

    def test_all_balances_use_single_query(self):

        self.post(
            self.cash,
            self.capital,
            "500000",
        )

        self.post(
            self.usd_cash,
            self.usd_capital,
            "1000",
        )

        with self.assertNumQueries(1):

            balances = get_all_account_balances()

        by_id = {
            item["account_id"]: item["balance"]
            for item in balances
        }

        self.assertEqual(len(balances), 7)

        self.assertEqual(
            by_id[self.cash.pk],
            Decimal("500000"),
        )

        self.assertEqual(
            by_id[self.capital.pk],
            Decimal("500000"),
        )

        self.assertEqual(
            by_id[self.usd_cash.pk],
            Decimal("1000"),
        )

        self.assertEqual(
            by_id[self.usd_capital.pk],
            Decimal("1000"),
        )

        self.assertEqual(
            by_id[self.expense.pk],
            Decimal("0"),
        )

    def test_historical_balances_use_single_query(self):

        today = timezone.localdate()
        yesterday = today - timedelta(days=1)

        self.post(
            self.cash,
            self.capital,
            "500000",
            entry_date=yesterday,
        )

        self.post(
            self.expense,
            self.cash,
            "100000",
            entry_date=today,
        )

        with self.assertNumQueries(1):

            balances = get_all_account_balances(
                currency_code="AFN",
                as_of=yesterday,
            )

        by_id = {
            item["account_id"]: item["balance"]
            for item in balances
        }

        self.assertEqual(len(balances), 5)

        self.assertEqual(
            by_id[self.cash.pk],
            Decimal("500000"),
        )

        self.assertEqual(
            by_id[self.expense.pk],
            Decimal("0"),
        )


from django.test import SimpleTestCase

from apps.accounting.services.balances import (
    get_all_account_balances,
)

from apps.accounting.services.exceptions import (
    InvalidJournalEntryError,
)


class BalanceInputValidationTests(SimpleTestCase):

    def test_invalid_currency_codes_rejected(self):

        for value in [
            "afn",
            "AF",
            "AFNN",
            "",
            " AFN",
            "AFN ",
            "123",
            123,
            True,
        ]:

            with self.subTest(value=value):

                with self.assertRaises(
                    InvalidJournalEntryError
                ):

                    get_all_account_balances(
                        currency_code=value,
                    )

    def test_invalid_include_inactive_rejected(self):

        for value in [
            "False",
            "True",
            0,
            1,
            None,
            [],
            {},
        ]:

            with self.subTest(value=value):

                with self.assertRaises(
                    InvalidJournalEntryError
                ):

                    get_all_account_balances(
                        include_inactive=value,
                    )
