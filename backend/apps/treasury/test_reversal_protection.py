from decimal import Decimal

from django.db import IntegrityError, transaction
from django.utils import timezone

from django.urls import reverse
from rest_framework.test import APIClient

from apps.accounting.services.exceptions import InvalidReversalError

from apps.accounting.models import (
    Account,
    JournalEntry,
    JournalEntryLine,
    JournalSequence,
)

from apps.accounting.services.reversal import (
    reverse_journal_entry,
)

from apps.accounting.services.numbering import (
    generate_journal_number,
)

from .models import CashTransaction
from .test_models import TreasuryFixtures


class TreasuryReversalProtectionTests(TreasuryFixtures):

    def create_treasury_operation(self):

        with transaction.atomic():

            self.prepare_test_opening_counts()

            journal = self.make_journal()

            movement = self.make_transaction(
                journal_entry=journal,
            )

            movement.save()

        return journal, movement

    def attempt_reversal(self, journal):

        with self.assertRaisesMessage(
            InvalidReversalError,
            "Module-generated journals must be reversed",
        ):

            reverse_journal_entry(
                user=self.owner,
                entry_id=journal.pk,
                reason="Test treasury reversal",
                reversal_date=self.today,
            )

    def test_treasury_service_reversal_rejected(self):

        journal, movement = (
            self.create_treasury_operation()
        )

        self.attempt_reversal(journal)

    def test_treasury_reversal_api_rejected(self):

        journal, movement = self.create_treasury_operation()

        client = APIClient()
        client.force_authenticate(user=self.owner)

        response = client.post(
            reverse(
                "accounting:journal-reverse",
                kwargs={"pk": journal.pk},
            ),
            {"reason": "Direct treasury reversal"},
            format="json",
        )

        self.assertEqual(response.status_code, 400)

        journal.refresh_from_db()
        movement.refresh_from_db()

        self.assertEqual(journal.status, "posted")
        self.assertEqual(movement.journal_entry_id, journal.pk)
        self.assertEqual(movement.amount, Decimal("1000.00"))

        self.assertEqual(JournalEntry.objects.count(), 1)
        self.assertEqual(JournalEntryLine.objects.count(), 2)
        self.assertEqual(CashTransaction.objects.count(), 1)

        self.assertFalse(
            JournalEntry.objects.filter(
                reversal_of=journal,
            ).exists()
        )

    def test_direct_status_change_rejected(self):

        journal, movement = (
            self.create_treasury_operation()
        )

        with self.assertRaises(IntegrityError):

            with transaction.atomic():

                JournalEntry.objects.filter(
                    pk=journal.pk,
                ).update(
                    status=JournalEntry.Status.REVERSED,
                )

        journal.refresh_from_db()

        self.assertEqual(
            journal.status,
            JournalEntry.Status.POSTED,
        )

    def test_direct_reversal_posting_rejected(self):

        journal, movement = (
            self.create_treasury_operation()
        )

        with self.assertRaisesMessage(
            IntegrityError,
            "Treasury journals cannot be reversed directly.",
        ):

            with transaction.atomic():

                reversal = JournalEntry.objects.create(
                    entry_number=generate_journal_number(
                        self.today
                    ),
                    entry_date=self.today,
                    description="Direct reversal test",
                    source_type="reversal",
                    source_reference=f"REV-{journal.pk}",
                    status="draft",
                    reversal_of=journal,
                    created_by=self.owner,
                )

                JournalEntryLine.objects.bulk_create([
                    JournalEntryLine(
                        journal_entry=reversal,
                        account_id=line.account_id,
                        line_number=line.line_number,
                        debit=line.credit,
                        credit=line.debit,
                    )
                    for line in journal.lines.all()
                ])

                JournalEntry.objects.filter(
                    pk=reversal.pk,
                ).update(
                    status="posted",
                    posted_by=self.owner,
                    posted_at=timezone.now(),
                )

    def test_ordinary_accounting_reversal_allowed(self):

        account = Account.objects.create(
            code="TEST-UNMANAGED-AFN",
            name_en="Unmanaged Asset AFN",
            name_fa="Unmanaged Asset AFN",
            account_type="asset",
            currency=self.afn,
            is_postable=True,
        )

        journal = self.make_journal(
            source_type="manual",
            lines=[
                {
                    "account_id": account.pk,
                    "debit": "1000.00",
                },
                {
                    "account_id": self.capital.pk,
                    "credit": "1000.00",
                },
            ],
        )

        reversal = reverse_journal_entry(
            user=self.owner,
            entry_id=journal.pk,
            reason="Ordinary reversal test",
            reversal_date=self.today,
        )

        journal.refresh_from_db()

        self.assertEqual(
            journal.status,
            "reversed",
        )

        self.assertEqual(
            reversal.status,
            "posted",
        )

        self.assertEqual(
            reversal.reversal_of_id,
            journal.pk,
        )

        self.assertEqual(
            reversal.lines.count(),
            2,
        )

    def test_failed_reversal_preserves_original_journal(self):

        journal, movement = (
            self.create_treasury_operation()
        )

        original_number = journal.entry_number
        original_description = journal.description
        original_posted_at = journal.posted_at

        self.attempt_reversal(journal)

        journal.refresh_from_db()

        self.assertEqual(journal.status, "posted")

        self.assertEqual(
            journal.entry_number,
            original_number,
        )

        self.assertEqual(
            journal.description,
            original_description,
        )

        self.assertEqual(
            journal.posted_at,
            original_posted_at,
        )

    def test_failed_reversal_preserves_cash_transaction(self):

        journal, movement = (
            self.create_treasury_operation()
        )

        original_reference = movement.reference

        self.attempt_reversal(journal)

        movement.refresh_from_db()

        self.assertEqual(
            CashTransaction.objects.count(),
            1,
        )

        self.assertEqual(
            movement.reference,
            original_reference,
        )

        self.assertEqual(
            movement.amount,
            Decimal("1000.00"),
        )

        self.assertEqual(
            movement.journal_entry_id,
            journal.pk,
        )

    def test_failed_reversal_preserves_ledger_balance(self):

        journal, movement = (
            self.create_treasury_operation()
        )

        def cash_balance():

            lines = JournalEntryLine.objects.filter(
                account=self.cash,
                journal_entry__status__in=[
                    "posted",
                    "reversed",
                ],
            )

            return sum(
                (
                    line.debit - line.credit
                    for line in lines
                ),
                Decimal("0"),
            )

        balance_before = cash_balance()

        self.attempt_reversal(journal)

        balance_after = cash_balance()

        self.assertEqual(
            balance_before,
            Decimal("1000.00"),
        )

        self.assertEqual(
            balance_before,
            balance_after,
        )

    def test_failed_reversal_leaves_no_orphan_journal(self):

        journal, movement = (
            self.create_treasury_operation()
        )

        sequence_before = list(
            JournalSequence.objects
            .order_by("year")
            .values_list("year", "last_number")
        )

        self.attempt_reversal(journal)

        self.assertEqual(
            JournalEntry.objects.count(),
            1,
        )

        self.assertEqual(
            JournalEntryLine.objects.count(),
            2,
        )

        self.assertFalse(
            JournalEntry.objects.filter(
                reversal_of=journal,
            ).exists()
        )

        sequence_after = list(
            JournalSequence.objects
            .order_by("year")
            .values_list("year", "last_number")
        )

        self.assertEqual(
            sequence_before,
            sequence_after,
        )
