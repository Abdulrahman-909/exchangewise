from datetime import date

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError
from django.test import TestCase
from django.utils import timezone

from apps.accounting.models import JournalEntry


User = get_user_model()


class JournalEntryModelTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.user = User.objects.create_user(
            username="accounting_test_user",
            role="owner",
        )

    def create_entry(self, **overrides):

        data = {
            "entry_number": "JE-000001",
            "entry_date": date.today(),
            "description": "Test journal entry",
            "source_type": JournalEntry.SourceType.MANUAL,
            "created_by": self.user,
        }

        data.update(overrides)

        return JournalEntry.objects.create(**data)

    def create_posted_entry(self, **overrides):

        from apps.accounting.models import (
            Account,
            JournalEntryLine,
        )
        from apps.currencies.models import Currency

        currency, _ = Currency.objects.get_or_create(
            code="AFN",
            defaults={
                "name_en": "Afghani",
                "name_fa": "Afghani",
                "decimal_places": 2,
            },
        )

        cash, _ = Account.objects.get_or_create(
            code="TEST-CASH-AFN",
            defaults={
                "name_en": "Test Cash",
                "name_fa": "Test Cash",
                "account_type": Account.AccountType.ASSET,
                "currency": currency,
                "is_postable": True,
            },
        )

        capital, _ = Account.objects.get_or_create(
            code="TEST-CAPITAL-AFN",
            defaults={
                "name_en": "Test Capital",
                "name_fa": "Test Capital",
                "account_type": Account.AccountType.EQUITY,
                "currency": currency,
                "is_postable": True,
            },
        )

        data = dict(overrides)

        target_status = data.pop(
            "status",
            JournalEntry.Status.POSTED,
        )

        posted_by = data.pop(
            "posted_by",
            self.user,
        )

        posted_at = data.pop(
            "posted_at",
            timezone.now(),
        )

        with transaction.atomic():

            entry = self.create_entry(
                status=JournalEntry.Status.DRAFT,
                **data,
            )

            original = entry.reversal_of

            if original is not None:

                JournalEntryLine.objects.bulk_create([
                    JournalEntryLine(
                        journal_entry=entry,
                        account_id=line.account_id,
                        line_number=line.line_number,
                        debit=line.credit,
                        credit=line.debit,
                    )
                    for line in original.lines.all()
                ])

            else:

                JournalEntryLine.objects.bulk_create([
                    JournalEntryLine(
                        journal_entry=entry,
                        account=cash,
                        line_number=1,
                        debit=100,
                        credit=0,
                    ),
                    JournalEntryLine(
                        journal_entry=entry,
                        account=capital,
                        line_number=2,
                        debit=0,
                        credit=100,
                    ),
                ])

            entry.status = JournalEntry.Status.POSTED
            entry.posted_by = posted_by
            entry.posted_at = posted_at

            entry.save(
                update_fields=[
                    "status",
                    "posted_by",
                    "posted_at",
                    "updated_at",
                ]
            )

            if original is not None:

                original.status = JournalEntry.Status.REVERSED

                original.save(
                    update_fields=[
                        "status",
                        "updated_at",
                    ]
                )

            if target_status == JournalEntry.Status.REVERSED:

                from apps.accounting.services.reversal import (
                    reverse_journal_entry,
                )

                self.user.role = "owner"
                self.user.save(update_fields=["role"])

                reverse_journal_entry(
                    user=self.user,
                    entry_id=entry.pk,
                    reason="Journal entry test reversal",
                )

                entry.refresh_from_db()

            return entry

    def test_create_draft_entry(self):

        entry = self.create_entry()

        self.assertEqual(
            entry.status,
            JournalEntry.Status.DRAFT,
        )

        self.assertIsNone(entry.posted_by)
        self.assertIsNone(entry.posted_at)

    def test_entry_string_representation(self):

        entry = self.create_entry()

        self.assertEqual(
            str(entry),
            "JE-000001 - draft",
        )

    def test_duplicate_entry_number_rejected(self):

        self.create_entry()

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                self.create_entry()

    def test_invalid_status_rejected(self):

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                self.create_entry(
                    status="invalid"
                )

    def test_invalid_source_type_rejected(self):

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                self.create_entry(
                    source_type="invalid"
                )

    def test_create_posted_entry(self):

        entry = self.create_posted_entry()

        self.assertEqual(
            entry.status,
            JournalEntry.Status.POSTED,
        )

        self.assertEqual(entry.posted_by, self.user)
        self.assertIsNotNone(entry.posted_at)

    def test_posted_entry_requires_posted_by(self):

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                self.create_posted_entry(
                    posted_by=None
                )

    def test_posted_entry_requires_posted_at(self):

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                self.create_posted_entry(
                    posted_at=None
                )

    def test_draft_cannot_have_posted_by(self):

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                self.create_entry(
                    posted_by=self.user
                )

    def test_draft_cannot_have_posted_at(self):

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                self.create_entry(
                    posted_at=timezone.now()
                )

    def test_reversed_entry_requires_metadata(self):

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                self.create_entry(
                    status=JournalEntry.Status.REVERSED
                )

    def test_reversed_entry_with_metadata(self):

        entry = self.create_posted_entry(
            status=JournalEntry.Status.REVERSED
        )

        self.assertEqual(
            entry.status,
            JournalEntry.Status.REVERSED,
        )

    def test_create_reversal_entry(self):

        original = self.create_posted_entry()

        reversal = self.create_posted_entry(
            entry_number="JE-000002",
            source_type=JournalEntry.SourceType.REVERSAL,
            reversal_of=original,
        )

        self.assertEqual(
            reversal.reversal_of,
            original,
        )

        self.assertEqual(
            original.reversal_entry,
            reversal,
        )

    def test_reversal_requires_original_entry(self):

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                self.create_entry(
                    source_type=JournalEntry.SourceType.REVERSAL
                )

    def test_non_reversal_cannot_reference_original(self):

        original = self.create_posted_entry()

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                self.create_entry(
                    entry_number="JE-000002",
                    reversal_of=original,
                )

    def test_entry_cannot_reverse_itself(self):

        entry = self.create_posted_entry()

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                JournalEntry.objects.filter(
                    pk=entry.pk
                ).update(
                    source_type=JournalEntry.SourceType.REVERSAL,
                    reversal_of_id=entry.pk,
                )

    def test_duplicate_reversal_rejected(self):

        original = self.create_posted_entry()

        self.create_posted_entry(
            entry_number="JE-000002",
            source_type=JournalEntry.SourceType.REVERSAL,
            reversal_of=original,
        )

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                self.create_posted_entry(
                    entry_number="JE-000003",
                    source_type=JournalEntry.SourceType.REVERSAL,
                    reversal_of=original,
                )

    def test_original_with_reversal_cannot_be_deleted(self):

        original = self.create_posted_entry()

        self.create_posted_entry(
            entry_number="JE-000002",
            source_type=JournalEntry.SourceType.REVERSAL,
            reversal_of=original,
        )

        with self.assertRaises(ProtectedError):
            original.delete()

    def test_entry_creator_cannot_be_deleted(self):

        self.create_entry()

        with self.assertRaises(ProtectedError):
            self.user.delete()

    def test_source_reference_is_preserved(self):

        entry = self.create_entry(
            source_type=JournalEntry.SourceType.REMITTANCE,
            source_reference="REM-000100",
        )

        entry.refresh_from_db()

        self.assertEqual(
            entry.source_reference,
            "REM-000100",
        )

    def test_direct_posted_insert_rejected(self):

        with self.assertRaisesMessage(
            IntegrityError,
            "Journal entries must be created as draft.",
        ):
            with transaction.atomic():

                self.create_entry(
                    status=JournalEntry.Status.POSTED,
                    posted_by=self.user,
                    posted_at=timezone.now(),
                )

    def test_empty_draft_cannot_be_posted(self):

        entry = self.create_entry()

        with self.assertRaisesMessage(
            IntegrityError,
            "A posted journal entry requires at least two lines.",
        ):
            with transaction.atomic():

                JournalEntry.objects.filter(
                    pk=entry.pk
                ).update(
                    status=JournalEntry.Status.POSTED,
                    posted_by=self.user,
                    posted_at=timezone.now(),
                )

        entry.refresh_from_db()

        self.assertEqual(
            entry.status,
            JournalEntry.Status.DRAFT,
        )

    def test_direct_posted_insert_rejected(self):

        with self.assertRaisesMessage(
            IntegrityError,
            "Journal entries must be created as draft.",
        ):
            with transaction.atomic():

                self.create_entry(
                    status=JournalEntry.Status.POSTED,
                    posted_by=self.user,
                    posted_at=timezone.now(),
                )

    def test_empty_draft_cannot_be_posted(self):

        entry = self.create_entry()

        with self.assertRaisesMessage(
            IntegrityError,
            "A posted journal entry requires at least two lines.",
        ):
            with transaction.atomic():

                JournalEntry.objects.filter(
                    pk=entry.pk
                ).update(
                    status=JournalEntry.Status.POSTED,
                    posted_by=self.user,
                    posted_at=timezone.now(),
                )

        entry.refresh_from_db()

        self.assertEqual(
            entry.status,
            JournalEntry.Status.DRAFT,
        )
