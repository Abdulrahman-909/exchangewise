from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime
from threading import Barrier

from django.contrib.auth import get_user_model
from django.db import close_old_connections, connections
from django.db import transaction
from django.test import TestCase, TransactionTestCase
from django.utils import timezone

from apps.accounting.models import (
    JournalEntry,
    JournalSequence,
)

from apps.accounting.services.exceptions import (
    InvalidJournalEntryError,
)

from apps.accounting.services.numbering import (
    MAX_SEQUENCE_NUMBER,
    generate_journal_number,
)


User = get_user_model()


class JournalNumberingTests(TestCase):

    def test_first_number_starts_at_one(self):

        number = generate_journal_number(
            date(2026, 12, 1)
        )

        self.assertEqual(
            number,
            "JE-2026-000001",
        )

    def test_sequential_numbers(self):

        numbers = [
            generate_journal_number(
                date(2026, 12, 1)
            )
            for _ in range(5)
        ]

        self.assertEqual(
            numbers,
            [
                "JE-2026-000001",
                "JE-2026-000002",
                "JE-2026-000003",
                "JE-2026-000004",
                "JE-2026-000005",
            ],
        )

    def test_years_have_independent_sequences(self):

        first = generate_journal_number(
            date(2026, 12, 31)
        )

        second = generate_journal_number(
            date(2027, 1, 1)
        )

        third = generate_journal_number(
            date(2026, 12, 31)
        )

        self.assertEqual(first, "JE-2026-000001")
        self.assertEqual(second, "JE-2027-000001")
        self.assertEqual(third, "JE-2026-000002")

    def test_default_date_uses_current_year(self):

        year = timezone.localdate().year

        number = generate_journal_number()

        self.assertEqual(
            number,
            f"JE-{year:04d}-000001",
        )

    def test_invalid_date_rejected(self):

        for value in (
            "2026-12-01",
            2026,
            True,
            datetime(2026, 12, 1),
        ):

            with self.subTest(value=value):

                with self.assertRaises(
                    InvalidJournalEntryError
                ):
                    generate_journal_number(value)

    def test_existing_journal_number_is_skipped(self):

        user = User.objects.create_user(
            username="numbering_test_owner",
            role="owner",
        )

        JournalEntry.objects.create(
            entry_number="JE-2026-000001",
            entry_date=date(2026, 12, 1),
            description="Existing journal entry",
            created_by=user,
        )

        number = generate_journal_number(
            date(2026, 12, 1)
        )

        self.assertEqual(
            number,
            "JE-2026-000002",
        )

    def test_sequence_value_is_persisted(self):

        for _ in range(3):

            generate_journal_number(
                date(2026, 12, 1)
            )

        sequence = JournalSequence.objects.get(
            year=2026
        )

        self.assertEqual(
            sequence.last_number,
            3,
        )

    def test_sequence_creation_is_rolled_back(self):

        with transaction.atomic():

            generate_journal_number(
                date(2026, 12, 1)
            )

            transaction.set_rollback(True)

        self.assertFalse(
            JournalSequence.objects.filter(
                year=2026
            ).exists()
        )

    def test_sequence_increment_is_rolled_back(self):

        generate_journal_number(
            date(2026, 12, 1)
        )

        with transaction.atomic():

            generate_journal_number(
                date(2026, 12, 1)
            )

            transaction.set_rollback(True)

        sequence = JournalSequence.objects.get(
            year=2026
        )

        self.assertEqual(
            sequence.last_number,
            1,
        )

    def test_sequence_limit_rejected(self):

        JournalSequence.objects.create(
            year=2026,
            last_number=MAX_SEQUENCE_NUMBER,
        )

        with self.assertRaises(
            InvalidJournalEntryError
        ):

            generate_journal_number(
                date(2026, 12, 1)
            )

        sequence = JournalSequence.objects.get(
            year=2026
        )

        self.assertEqual(
            sequence.last_number,
            MAX_SEQUENCE_NUMBER,
        )

    def test_numbering_beyond_six_digits(self):

        JournalSequence.objects.create(
            year=2026,
            last_number=999999,
        )

        number = generate_journal_number(
            date(2026, 12, 1)
        )

        self.assertEqual(
            number,
            "JE-2026-1000000",
        )


class JournalNumberingConcurrencyTests(
    TransactionTestCase
):

    def generate_concurrently(
        self,
        worker_count=10,
    ):

        barrier = Barrier(worker_count)

        def worker():

            close_old_connections()

            try:

                barrier.wait(timeout=30)

                return generate_journal_number(
                    date(2026, 12, 1)
                )

            finally:

                connections.close_all()

        with ThreadPoolExecutor(
            max_workers=worker_count
        ) as executor:

            futures = [
                executor.submit(worker)
                for _ in range(worker_count)
            ]

            return [
                future.result(timeout=60)
                for future in futures
            ]

    def test_concurrent_sequence_creation(self):

        numbers = self.generate_concurrently(
            worker_count=10
        )

        self.assertEqual(len(numbers), 10)
        self.assertEqual(len(set(numbers)), 10)

        self.assertEqual(
            JournalSequence.objects.filter(
                year=2026
            ).count(),
            1,
        )

        sequence = JournalSequence.objects.get(
            year=2026
        )

        self.assertEqual(
            sequence.last_number,
            10,
        )

        self.assertEqual(
            set(numbers),
            {
                f"JE-2026-{number:06d}"
                for number in range(1, 11)
            },
        )

    def test_concurrent_existing_sequence(self):

        JournalSequence.objects.create(
            year=2026,
            last_number=100,
        )

        numbers = self.generate_concurrently(
            worker_count=10
        )

        self.assertEqual(len(numbers), 10)
        self.assertEqual(len(set(numbers)), 10)

        self.assertEqual(
            set(numbers),
            {
                f"JE-2026-{number:06d}"
                for number in range(101, 111)
            },
        )

        sequence = JournalSequence.objects.get(
            year=2026
        )

        self.assertEqual(
            sequence.last_number,
            110,
        )
