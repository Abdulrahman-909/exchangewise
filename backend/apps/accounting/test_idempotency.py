from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier

from django.contrib.auth import get_user_model
from django.db import (
    IntegrityError,
    close_old_connections,
    connections,
    transaction,
)
from django.test import TestCase, TransactionTestCase
from django.utils import timezone

from apps.accounting.models import (
    Account,
    JournalEntry,
    JournalEntryLine,
    JournalSequence,
)
from apps.currencies.models import Currency

from apps.accounting.services.exceptions import (
    DuplicateTransactionError,
)
from apps.accounting.services.posting import (
    post_journal_entry,
)


User = get_user_model()


class PostingFixtures:

    def create_fixtures(self):

        self.owner = User.objects.create_user(
            username="idempotency_owner",
            role="owner",
        )

        self.afn = Currency.objects.create(
            code="AFN",
            name_en="Afghani",
            name_fa="Afghani",
            decimal_places=2,
        )

        self.cash = Account.objects.create(
            code="1100-AFN",
            name_en="Cash",
            name_fa="Cash",
            account_type=Account.AccountType.ASSET,
            currency=self.afn,
            is_postable=True,
        )

        self.capital = Account.objects.create(
            code="3100-AFN",
            name_en="Capital",
            name_fa="Capital",
            account_type=Account.AccountType.EQUITY,
            currency=self.afn,
            is_postable=True,
        )

        self.entry_date = timezone.localdate()

    def valid_lines(self, amount="500000"):

        return [
            {
                "account_id": self.cash.pk,
                "debit": amount,
            },
            {
                "account_id": self.capital.pk,
                "credit": amount,
            },
        ]

    def post(self, **overrides):

        data = {
            "user": self.owner,
            "description": "Opening capital",
            "entry_date": self.entry_date,
            "source_type": JournalEntry.SourceType.OPENING,
            "source_reference": "OPENING-001",
            "lines": self.valid_lines(),
        }

        data.update(overrides)

        return post_journal_entry(**data)


class IdempotencyTests(PostingFixtures, TestCase):

    def setUp(self):

        self.create_fixtures()

    def test_new_reference_creates_entry(self):

        entry = self.post()

        self.assertEqual(
            entry.source_reference,
            "OPENING-001",
        )

        self.assertEqual(
            entry.status,
            JournalEntry.Status.POSTED,
        )

        self.assertEqual(
            JournalEntry.objects.count(),
            1,
        )

    def test_identical_request_returns_existing_entry(self):

        first = self.post()
        second = self.post()

        self.assertEqual(first.pk, second.pk)

        self.assertEqual(
            JournalEntry.objects.count(),
            1,
        )

        self.assertEqual(
            JournalEntryLine.objects.count(),
            2,
        )

    def test_duplicate_does_not_increment_sequence(self):

        self.post()
        self.post()
        self.post()

        sequence = JournalSequence.objects.get(
            year=self.entry_date.year
        )

        self.assertEqual(sequence.last_number, 1)

    def test_same_reference_different_amount_rejected(self):

        self.post()

        with self.assertRaises(DuplicateTransactionError):

            self.post(
                lines=self.valid_lines("600000")
            )

        self.assertEqual(
            JournalEntry.objects.count(),
            1,
        )

    def test_same_reference_different_description_rejected(self):

        self.post()

        with self.assertRaises(DuplicateTransactionError):

            self.post(
                description="Different description"
            )

    def test_same_reference_different_date_rejected(self):

        self.post()

        with self.assertRaises(DuplicateTransactionError):

            self.post(
                entry_date=(
                    self.entry_date - timedelta(days=1)
                )
            )

    def test_same_reference_different_user_rejected(self):

        self.post()

        another_user = User.objects.create_user(
            username="another_owner",
            role="owner",
        )

        with self.assertRaises(DuplicateTransactionError):

            self.post(user=another_user)

    def test_different_line_order_rejected(self):

        self.post()

        with self.assertRaises(DuplicateTransactionError):

            self.post(
                lines=list(
                    reversed(self.valid_lines())
                )
            )

    def test_same_reference_different_source_allowed(self):

        first = self.post()

        second = self.post(
            source_type=JournalEntry.SourceType.MANUAL
        )

        self.assertNotEqual(first.pk, second.pk)

        self.assertEqual(
            JournalEntry.objects.count(),
            2,
        )

    def test_empty_references_are_independent(self):

        first = self.post(source_reference="")
        second = self.post(source_reference="")

        self.assertNotEqual(first.pk, second.pk)

        self.assertEqual(
            JournalEntry.objects.count(),
            2,
        )

    def test_reference_whitespace_is_normalized(self):

        first = self.post()

        second = self.post(
            source_reference="  OPENING-001  "
        )

        self.assertEqual(first.pk, second.pk)

    def test_database_rejects_duplicate_reference(self):

        self.post()

        with self.assertRaises(IntegrityError):

            with transaction.atomic():

                JournalEntry.objects.create(
                    entry_number="JE-TEST-999999",
                    entry_date=self.entry_date,
                    description="Duplicate reference",
                    source_type=JournalEntry.SourceType.OPENING,
                    source_reference="OPENING-001",
                    created_by=self.owner,
                )

        self.assertEqual(
            JournalEntry.objects.count(),
            1,
        )


class ConcurrentPostingTests(
    PostingFixtures,
    TransactionTestCase,
):

    def setUp(self):

        self.create_fixtures()

    def run_concurrently(self, requests):

        barrier = Barrier(len(requests))

        def worker(overrides):

            close_old_connections()

            try:

                barrier.wait(timeout=30)

                try:

                    entry = self.post(**overrides)

                    return ("posted", entry.pk)

                except DuplicateTransactionError:

                    return ("duplicate", None)

            finally:

                connections.close_all()

        with ThreadPoolExecutor(
            max_workers=len(requests)
        ) as executor:

            futures = [
                executor.submit(worker, request)
                for request in requests
            ]

            return [
                future.result(timeout=60)
                for future in futures
            ]

    def test_concurrent_identical_requests(self):

        results = self.run_concurrently(
            [{} for _ in range(10)]
        )

        self.assertTrue(
            all(
                status == "posted"
                for status, _ in results
            )
        )

        self.assertEqual(
            len({pk for _, pk in results}),
            1,
        )

        self.assertEqual(
            JournalEntry.objects.count(),
            1,
        )

        self.assertEqual(
            JournalEntryLine.objects.count(),
            2,
        )

        sequence = JournalSequence.objects.get(
            year=self.entry_date.year
        )

        self.assertEqual(sequence.last_number, 1)

    def test_concurrent_independent_requests(self):

        requests = [
            {
                "source_reference": f"OPENING-{i:03d}",
            }
            for i in range(1, 11)
        ]

        results = self.run_concurrently(requests)

        self.assertTrue(
            all(
                status == "posted"
                for status, _ in results
            )
        )

        self.assertEqual(
            len({pk for _, pk in results}),
            10,
        )

        self.assertEqual(
            JournalEntry.objects.count(),
            10,
        )

        self.assertEqual(
            JournalEntryLine.objects.count(),
            20,
        )

        sequence = JournalSequence.objects.get(
            year=self.entry_date.year
        )

        self.assertEqual(sequence.last_number, 10)

    def test_concurrent_conflicting_requests(self):

        requests = [
            {
                "lines": self.valid_lines(
                    str(100000 + i * 1000)
                ),
            }
            for i in range(10)
        ]

        results = self.run_concurrently(requests)

        successful = [
            pk
            for status, pk in results
            if status == "posted"
        ]

        rejected = [
            status
            for status, _ in results
            if status == "duplicate"
        ]

        self.assertEqual(len(successful), 1)
        self.assertEqual(len(rejected), 9)

        self.assertEqual(
            JournalEntry.objects.count(),
            1,
        )

        self.assertEqual(
            JournalEntryLine.objects.count(),
            2,
        )

        sequence = JournalSequence.objects.get(
            year=self.entry_date.year
        )

        self.assertEqual(sequence.last_number, 1)


from unittest.mock import patch

from apps.accounting.services.exceptions import (
    InactiveAccountError,
    InvalidCurrencyError,
)

from apps.accounting.services.balances import (
    get_account_balance,
)


class IdempotencyRegressionTests(PostingFixtures, TestCase):

    def setUp(self):
        self.create_fixtures()

    def ledger_snapshot(self):

        return {
            "entries": list(
                JournalEntry.objects.order_by("pk").values()
            ),
            "lines": list(
                JournalEntryLine.objects.order_by("pk").values()
            ),
            "sequences": list(
                JournalSequence.objects.order_by("pk").values()
            ),
            "cash_balance": get_account_balance(
                account_id=self.cash.pk
            ),
            "capital_balance": get_account_balance(
                account_id=self.capital.pk
            ),
        }

    def test_retry_after_account_deactivation(self):

        first = self.post()

        self.cash.is_active = False
        self.cash.save(update_fields=["is_active"])

        before = self.ledger_snapshot()

        second = self.post()

        self.assertEqual(first.pk, second.pk)
        self.assertEqual(before, self.ledger_snapshot())

    def test_retry_after_currency_deactivation(self):

        first = self.post()

        self.afn.is_active = False
        self.afn.save(update_fields=["is_active"])

        before = self.ledger_snapshot()

        second = self.post()

        self.assertEqual(first.pk, second.pk)
        self.assertEqual(before, self.ledger_snapshot())

    def test_retry_without_date_on_next_day(self):

        first = self.post(entry_date=None)

        before = self.ledger_snapshot()

        tomorrow = first.entry_date + timedelta(days=1)

        with patch(
            "apps.accounting.services.posting.timezone.localdate",
            return_value=tomorrow,
        ):

            second = self.post(entry_date=None)

        self.assertEqual(first.pk, second.pk)
        self.assertEqual(first.entry_date, second.entry_date)
        self.assertEqual(before, self.ledger_snapshot())

    def test_new_entry_rejects_inactive_account(self):

        self.post()

        self.cash.is_active = False
        self.cash.save(update_fields=["is_active"])

        before = self.ledger_snapshot()

        with self.assertRaises(InactiveAccountError):

            self.post(
                source_reference="OPENING-002",
            )

        self.assertEqual(before, self.ledger_snapshot())

    def test_new_entry_rejects_inactive_currency(self):

        self.post()

        self.afn.is_active = False
        self.afn.save(update_fields=["is_active"])

        before = self.ledger_snapshot()

        with self.assertRaises(InvalidCurrencyError):

            self.post(
                source_reference="OPENING-002",
            )

        self.assertEqual(before, self.ledger_snapshot())

    def test_changed_amount_after_deactivation_conflicts(self):

        self.post()

        self.cash.is_active = False
        self.cash.save(update_fields=["is_active"])

        before = self.ledger_snapshot()

        with self.assertRaises(DuplicateTransactionError):

            self.post(
                lines=self.valid_lines("600000"),
            )

        self.assertEqual(before, self.ledger_snapshot())

    def test_retry_preserves_journal_sequence(self):

        first = self.post()

        before = self.ledger_snapshot()

        for _ in range(5):

            repeated = self.post()

            self.assertEqual(first.pk, repeated.pk)

        self.assertEqual(before, self.ledger_snapshot())

    def test_retry_preserves_account_balances(self):

        first = self.post()

        before = self.ledger_snapshot()

        self.cash.is_active = False
        self.cash.save(update_fields=["is_active"])

        self.afn.is_active = False
        self.afn.save(update_fields=["is_active"])

        repeated = self.post()

        self.assertEqual(first.pk, repeated.pk)
        self.assertEqual(before, self.ledger_snapshot())



class ConcurrentUniqueReferenceTests(ConcurrentPostingTests):

    def test_unique_reference_race_with_independent_accounts(self):

        from apps.accounting.services.idempotency import (
            find_existing_entry,
        )

        second_owner = User.objects.create_user(
            username="second_race_owner",
            role="owner",
        )

        usd = Currency.objects.create(
            code="USD",
            name_en="US Dollar",
            name_fa="Dollar",
            decimal_places=2,
        )

        usd_cash = Account.objects.create(
            code="1100-USD",
            name_en="USD Cash",
            name_fa="USD Cash",
            account_type=Account.AccountType.ASSET,
            currency=usd,
            is_postable=True,
        )

        usd_capital = Account.objects.create(
            code="3100-USD",
            name_en="USD Capital",
            name_fa="USD Capital",
            account_type=Account.AccountType.EQUITY,
            currency=usd,
            is_postable=True,
        )

        lookup_barrier = Barrier(2)

        def synchronized_lookup(**kwargs):

            existing = find_existing_entry(**kwargs)

            if existing is None:
                lookup_barrier.wait(timeout=30)

            return existing

        requests = [
            {},
            {
                "user": second_owner,
                "lines": [
                    {
                        "account_id": usd_cash.pk,
                        "debit": "1000.00",
                    },
                    {
                        "account_id": usd_capital.pk,
                        "credit": "1000.00",
                    },
                ],
            },
        ]

        with patch(
            "apps.accounting.services.posting.find_existing_entry",
            side_effect=synchronized_lookup,
        ):

            results = self.run_concurrently(requests)

        successful = [
            pk
            for status, pk in results
            if status == "posted"
        ]

        rejected = [
            status
            for status, _ in results
            if status == "duplicate"
        ]

        self.assertEqual(len(successful), 1)
        self.assertEqual(len(rejected), 1)

        self.assertEqual(
            JournalEntry.objects.count(),
            1,
        )

        self.assertEqual(
            JournalEntryLine.objects.count(),
            2,
        )

        entry = JournalEntry.objects.get()

        self.assertEqual(
            entry.status,
            JournalEntry.Status.POSTED,
        )

        self.assertEqual(
            entry.source_reference,
            "OPENING-001",
        )

        sequence = JournalSequence.objects.get(
            year=self.entry_date.year,
        )

        self.assertEqual(sequence.last_number, 1)
