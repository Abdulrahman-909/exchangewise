from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from decimal import Decimal
from threading import Barrier
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.db import close_old_connections, connections
from django.test import TestCase, TransactionTestCase
from django.utils import timezone

from apps.accounting.models import (
    Account,
    JournalEntry,
    JournalEntryLine,
    JournalSequence,
)
from apps.currencies.models import Currency

from apps.accounting.services.balances import (
    get_account_balance,
)

from apps.accounting.services.exceptions import (
    AccountingPermissionError,
    AlreadyReversedError,
    InvalidReversalError,
)

from apps.accounting.services.posting import (
    post_journal_entry,
)

from apps.accounting.services.reversal import (
    reverse_journal_entry,
)


User = get_user_model()


class ReversalFixtures:

    def create_fixtures(self):

        self.owner = User.objects.create_user(
            username="reversal_owner",
            role="owner",
        )

        self.afn = Currency.objects.create(
            code="AFN",
            name_en="Afghani",
            name_fa="Afghani",
            decimal_places=2,
        )

        self.usd = Currency.objects.create(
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

        self.cash = create_account(
            "1100-AFN",
            Account.AccountType.ASSET,
            self.afn,
        )

        self.capital = create_account(
            "3100-AFN",
            Account.AccountType.EQUITY,
            self.afn,
        )

        self.usd_cash = create_account(
            "1100-USD",
            Account.AccountType.ASSET,
            self.usd,
        )

        self.usd_capital = create_account(
            "3100-USD",
            Account.AccountType.EQUITY,
            self.usd,
        )

        self.today = timezone.localdate()

        self.original = post_journal_entry(
            user=self.owner,
            description="Opening capital",
            entry_date=self.today,
            source_type=JournalEntry.SourceType.OPENING,
            source_reference="OPENING-REV-001",
            lines=[
                {
                    "account_id": self.cash.pk,
                    "debit": "500000",
                },
                {
                    "account_id": self.capital.pk,
                    "credit": "500000",
                },
            ],
        )

    def reverse(self, **overrides):

        data = {
            "user": self.owner,
            "entry_id": self.original.pk,
            "reason": "Incorrect transaction",
            "reversal_date": self.today,
        }

        data.update(overrides)

        return reverse_journal_entry(**data)

    def balance(self, account, as_of=None):

        return get_account_balance(
            account_id=account.pk,
            as_of=as_of,
        )


class ReversalServiceTests(
    ReversalFixtures,
    TestCase,
):

    def setUp(self):

        self.create_fixtures()

    def test_successful_reversal(self):

        reversal = self.reverse()

        self.assertEqual(
            reversal.status,
            JournalEntry.Status.POSTED,
        )

        self.assertEqual(
            reversal.source_type,
            JournalEntry.SourceType.REVERSAL,
        )

        self.assertEqual(
            JournalEntry.objects.count(),
            2,
        )

    def test_original_status_is_reversed(self):

        self.reverse()

        self.original.refresh_from_db()

        self.assertEqual(
            self.original.status,
            JournalEntry.Status.REVERSED,
        )

    def test_debit_and_credit_are_swapped(self):

        reversal = self.reverse()

        original_lines = list(
            self.original.lines.order_by("line_number")
        )

        reversed_lines = list(
            reversal.lines.order_by("line_number")
        )

        self.assertEqual(
            len(original_lines),
            len(reversed_lines),
        )

        for original, reversed_line in zip(
            original_lines,
            reversed_lines,
        ):

            self.assertEqual(
                original.account_id,
                reversed_line.account_id,
            )

            self.assertEqual(
                original.debit,
                reversed_line.credit,
            )

            self.assertEqual(
                original.credit,
                reversed_line.debit,
            )

    def test_original_lines_are_preserved(self):

        before = list(
            self.original.lines
            .order_by("line_number")
            .values_list(
                "pk",
                "account_id",
                "debit",
                "credit",
                "description",
            )
        )

        self.reverse()

        after = list(
            self.original.lines
            .order_by("line_number")
            .values_list(
                "pk",
                "account_id",
                "debit",
                "credit",
                "description",
            )
        )

        self.assertEqual(before, after)

    def test_reversal_offsets_balance(self):

        self.assertEqual(
            self.balance(self.cash),
            Decimal("500000"),
        )

        self.reverse()

        self.assertEqual(
            self.balance(self.cash),
            Decimal("0"),
        )

        self.assertEqual(
            self.balance(self.capital),
            Decimal("0"),
        )

    def test_historical_balance_is_preserved(self):

        yesterday = self.today - timedelta(days=1)

        original = post_journal_entry(
            user=self.owner,
            description="Historical transaction",
            entry_date=yesterday,
            lines=[
                {
                    "account_id": self.usd_cash.pk,
                    "debit": "1000",
                },
                {
                    "account_id": self.usd_capital.pk,
                    "credit": "1000",
                },
            ],
        )

        self.reverse(entry_id=original.pk)

        self.assertEqual(
            self.balance(
                self.usd_cash,
                as_of=yesterday,
            ),
            Decimal("1000"),
        )

        self.assertEqual(
            self.balance(self.usd_cash),
            Decimal("0"),
        )

    def test_reversal_has_new_journal_number(self):

        reversal = self.reverse()

        self.assertNotEqual(
            self.original.entry_number,
            reversal.entry_number,
        )

        sequence = JournalSequence.objects.get(
            year=self.today.year
        )

        self.assertEqual(sequence.last_number, 2)

    def test_reversal_reference(self):

        reversal = self.reverse()

        self.assertEqual(
            reversal.reversal_of_id,
            self.original.pk,
        )

        self.assertEqual(
            reversal.source_reference,
            f"REV-{self.original.pk}",
        )

    def test_reversal_posting_metadata(self):

        reversal = self.reverse()

        self.assertEqual(
            reversal.created_by_id,
            self.owner.pk,
        )

        self.assertEqual(
            reversal.posted_by_id,
            self.owner.pk,
        )

        self.assertIsNotNone(
            reversal.posted_at
        )

        self.assertEqual(
            reversal.entry_date,
            self.today,
        )

    def test_reversal_reason_is_recorded(self):

        reversal = self.reverse(
            reason="  Incorrect amount  "
        )

        self.assertIn(
            "Incorrect amount",
            reversal.description,
        )

        self.assertIn(
            self.original.entry_number,
            reversal.description,
        )

        self.assertTrue(
            reversal.description.endswith(
                "Incorrect amount"
            )
        )

    def test_double_reversal_rejected(self):

        self.reverse()

        with self.assertRaises(AlreadyReversedError):

            self.reverse()

        self.assertEqual(
            JournalEntry.objects.count(),
            2,
        )

    def test_draft_reversal_rejected(self):

        draft = JournalEntry.objects.create(
            entry_number="JE-DRAFT-REV-001",
            entry_date=self.today,
            description="Draft entry",
            created_by=self.owner,
            status=JournalEntry.Status.DRAFT,
        )

        with self.assertRaises(InvalidReversalError):

            self.reverse(entry_id=draft.pk)

    def test_reversal_of_reversal_rejected(self):

        reversal = self.reverse()

        with self.assertRaises(InvalidReversalError):

            self.reverse(entry_id=reversal.pk)

    def test_missing_entry_rejected(self):

        missing_id = (
            JournalEntry.objects
            .order_by("-pk")
            .first().pk + 1
        )

        with self.assertRaises(InvalidReversalError):

            self.reverse(entry_id=missing_id)

    def test_invalid_entry_id_rejected(self):

        for value in (None, True, 0, -1, "1"):

            with self.subTest(value=value):

                with self.assertRaises(
                    InvalidReversalError
                ):

                    self.reverse(entry_id=value)

    def test_empty_reason_rejected(self):

        for value in ("", "   ", None, 123):

            with self.subTest(value=value):

                with self.assertRaises(
                    InvalidReversalError
                ):

                    self.reverse(reason=value)

    def test_long_reason_rejected(self):

        with self.assertRaises(InvalidReversalError):

            self.reverse(reason="A" * 1001)

    def test_invalid_date_rejected(self):

        for value in ("2026-12-01", timezone.now()):

            with self.subTest(value=value):

                with self.assertRaises(
                    InvalidReversalError
                ):

                    self.reverse(reversal_date=value)

    def test_future_date_rejected(self):

        with self.assertRaises(InvalidReversalError):

            self.reverse(
                reversal_date=(
                    self.today + timedelta(days=1)
                )
            )

    def test_date_before_original_rejected(self):

        with self.assertRaises(InvalidReversalError):

            self.reverse(
                reversal_date=(
                    self.today - timedelta(days=1)
                )
            )

    def test_cashier_cannot_reverse(self):

        cashier = User.objects.create_user(
            username="reversal_cashier",
            role="cashier",
        )

        with self.assertRaises(
            AccountingPermissionError
        ):

            self.reverse(user=cashier)

    def test_inactive_user_cannot_reverse(self):

        User.objects.filter(
            pk=self.owner.pk
        ).update(is_active=False)

        with self.assertRaises(
            AccountingPermissionError
        ):

            self.reverse()

    def test_inactive_account_can_be_reversed(self):

        Account.objects.filter(
            pk=self.cash.pk
        ).update(is_active=False)

        self.reverse()

        self.assertEqual(
            self.balance(self.cash),
            Decimal("0"),
        )

    def test_multi_currency_reversal(self):

        original = post_journal_entry(
            user=self.owner,
            description="Multi-currency transaction",
            lines=[
                {
                    "account_id": self.cash.pk,
                    "debit": "70000",
                },
                {
                    "account_id": self.capital.pk,
                    "credit": "70000",
                },
                {
                    "account_id": self.usd_cash.pk,
                    "debit": "1000",
                },
                {
                    "account_id": self.usd_capital.pk,
                    "credit": "1000",
                },
            ],
        )

        reversal = self.reverse(
            entry_id=original.pk
        )

        self.assertEqual(
            reversal.lines.count(),
            4,
        )

        self.assertEqual(
            self.balance(self.cash),
            Decimal("500000"),
        )

        self.assertEqual(
            self.balance(self.usd_cash),
            Decimal("0"),
        )

        self.assertEqual(
            self.balance(self.usd_capital),
            Decimal("0"),
        )

    def test_reversal_rolls_back_on_failure(self):

        with patch(
            "apps.accounting.services.reversal."
            "JournalEntryLine.objects.bulk_create",
            side_effect=RuntimeError("Simulated failure"),
        ):

            with self.assertRaises(RuntimeError):

                self.reverse()

        self.original.refresh_from_db()

        self.assertEqual(
            self.original.status,
            JournalEntry.Status.POSTED,
        )

        self.assertEqual(
            JournalEntry.objects.count(),
            1,
        )

        self.assertEqual(
            JournalEntryLine.objects.count(),
            2,
        )

        self.assertEqual(
            self.balance(self.cash),
            Decimal("500000"),
        )

        sequence = JournalSequence.objects.get(
            year=self.today.year
        )

        self.assertEqual(sequence.last_number, 1)

        reversal = self.reverse()

        sequence.refresh_from_db()

        self.assertEqual(sequence.last_number, 2)

        self.assertEqual(
            reversal.status,
            JournalEntry.Status.POSTED,
        )


class ReversalConcurrencyTests(
    ReversalFixtures,
    TransactionTestCase,
):

    def setUp(self):

        self.create_fixtures()

    def test_concurrent_reversal_requests(self):

        users = [
            User.objects.create_user(
                username=f"reversal_worker_{i}",
                role="owner",
            )
            for i in range(5)
        ]

        barrier = Barrier(len(users))

        def worker(user):

            close_old_connections()

            try:

                barrier.wait(timeout=30)

                try:

                    reversal = self.reverse(
                        user=user
                    )

                    return (
                        "reversed",
                        reversal.pk,
                    )

                except AlreadyReversedError:

                    return (
                        "rejected",
                        None,
                    )

            finally:

                connections.close_all()

        with ThreadPoolExecutor(
            max_workers=len(users)
        ) as executor:

            futures = [
                executor.submit(worker, user)
                for user in users
            ]

            results = [
                future.result(timeout=60)
                for future in futures
            ]

        successful = [
            pk
            for status, pk in results
            if status == "reversed"
        ]

        rejected = [
            status
            for status, _ in results
            if status == "rejected"
        ]

        self.assertEqual(len(successful), 1)
        self.assertEqual(len(rejected), 4)

        self.assertEqual(
            JournalEntry.objects.count(),
            2,
        )

        self.assertEqual(
            JournalEntryLine.objects.count(),
            4,
        )

        self.original.refresh_from_db()

        self.assertEqual(
            self.original.status,
            JournalEntry.Status.REVERSED,
        )

        self.assertEqual(
            self.balance(self.cash),
            Decimal("0"),
        )

        sequence = JournalSequence.objects.get(
            year=self.today.year
        )

        self.assertEqual(sequence.last_number, 2)
