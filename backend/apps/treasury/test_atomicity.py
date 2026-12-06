from decimal import Decimal

from django.db import IntegrityError, transaction, connection
from django.test import TransactionTestCase

from apps.accounting.models import JournalEntry, JournalEntryLine

from .models import CashTransaction
from .test_models import TreasuryFixtures


class TreasuryAtomicityTests(TransactionTestCase):

    def setUp(self):

        super().setUp()

        TreasuryFixtures.setUpTestData.__func__(self)

        self.prepare_test_opening_counts()

    make_journal = TreasuryFixtures.make_journal
    make_transaction = TreasuryFixtures.make_transaction
    prepare_test_opening_counts = TreasuryFixtures.prepare_test_opening_counts

    def assert_empty_ledger(self):

        self.assertEqual(
            JournalEntry.objects.count(),
            0,
        )

        self.assertEqual(
            JournalEntryLine.objects.count(),
            0,
        )

        self.assertEqual(
            CashTransaction.objects.count(),
            0,
        )

    def test_orphan_journal_commit_rejected(self):

        with self.assertRaisesMessage(
            IntegrityError,
            "Treasury journal requires a cash transaction before commit.",
        ):
            with transaction.atomic():

                self.make_journal()

                self.assertEqual(
                    JournalEntry.objects.count(),
                    1,
                )

        self.assert_empty_ledger()

    def test_journal_and_transaction_commit_allowed(self):

        with transaction.atomic():

            journal = self.make_journal()

            movement = self.make_transaction(
                journal_entry=journal,
            )

            movement.save()

        journal.refresh_from_db()
        movement.refresh_from_db()

        self.assertEqual(journal.status, "posted")

        self.assertEqual(
            movement.journal_entry_id,
            journal.pk,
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
            CashTransaction.objects.count(),
            1,
        )

    def test_invalid_transaction_rolls_back_journal(self):

        with self.assertRaisesMessage(
            IntegrityError,
            "Cash in journal debit does not match transaction.",
        ):
            with transaction.atomic():

                journal = self.make_journal()

                movement = self.make_transaction(
                    journal_entry=journal,
                    amount=Decimal("500.00"),
                )

                movement.save()

        self.assert_empty_ledger()

    def test_application_error_rolls_back_everything(self):

        with self.assertRaisesMessage(
            RuntimeError,
            "Simulated application failure",
        ):
            with transaction.atomic():

                journal = self.make_journal()

                movement = self.make_transaction(
                    journal_entry=journal,
                )

                movement.save()

                raise RuntimeError(
                    "Simulated application failure"
                )

        self.assert_empty_ledger()

    def test_immediate_constraint_check_rejects_orphan(self):

        with self.assertRaisesMessage(
            IntegrityError,
            "Treasury journal requires a cash transaction before commit.",
        ):
            with transaction.atomic():

                self.make_journal()

                with connection.cursor() as cursor:

                    cursor.execute(
                        "SET CONSTRAINTS treasury_journal_consistency IMMEDIATE"
                    )

        self.assert_empty_ledger()

    def test_immediate_constraint_check_accepts_complete_operation(self):

        with transaction.atomic():

            journal = self.make_journal()

            movement = self.make_transaction(
                journal_entry=journal,
            )

            movement.save()

            with connection.cursor() as cursor:

                cursor.execute(
                    "SET CONSTRAINTS treasury_journal_consistency IMMEDIATE"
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
            CashTransaction.objects.count(),
            1,
        )
