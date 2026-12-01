from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.utils import timezone

from apps.accounting.models import (
    Account,
    JournalEntry,
    JournalEntryLine,
)
from apps.accounting.services.posting import post_journal_entry
from apps.accounting.services.reversal import reverse_journal_entry
from apps.currencies.models import Currency


User = get_user_model()


class ProtectionFixtures:

    def setUp(self):

        self.owner = User.objects.create_user(
            username="protection_owner",
            password="TestPassword123",
            role="owner",
        )

        self.afn = Currency.objects.create(
            code="AFN",
            name_en="Afghani",
            name_fa="Afghani",
            decimal_places=2,
        )

        self.cash = Account.objects.create(
            code="TEST-CASH",
            name_en="Cash",
            name_fa="Cash",
            account_type=Account.AccountType.ASSET,
            currency=self.afn,
            is_postable=True,
        )

        self.capital = Account.objects.create(
            code="TEST-CAPITAL",
            name_en="Capital",
            name_fa="Capital",
            account_type=Account.AccountType.EQUITY,
            currency=self.afn,
            is_postable=True,
        )

        self.entry = post_journal_entry(
            user=self.owner,
            description="Protection test",
            source_type=JournalEntry.SourceType.OPENING,
            source_reference="PROTECTION-001",
            lines=[
                {
                    "account_id": self.cash.pk,
                    "debit": "1000",
                    "credit": "0",
                },
                {
                    "account_id": self.capital.pk,
                    "debit": "0",
                    "credit": "1000",
                },
            ],
        )

class DatabaseProtectionTests(ProtectionFixtures, TestCase):

    def test_posted_description_cannot_be_changed(self):

        with self.assertRaisesMessage(
            IntegrityError,
            "Posted journal entry data cannot be modified.",
        ):
            with transaction.atomic():
                JournalEntry.objects.filter(
                    pk=self.entry.pk
                ).update(description="Changed")

        self.entry.refresh_from_db()

        self.assertEqual(
            self.entry.description,
            "Protection test",
        )

    def test_posted_entry_cannot_return_to_draft(self):

        with self.assertRaisesMessage(
            IntegrityError,
            "Posted journal entries cannot return to draft.",
        ):
            with transaction.atomic():
                JournalEntry.objects.filter(
                    pk=self.entry.pk
                ).update(
                    status=JournalEntry.Status.DRAFT,
                    posted_by=None,
                    posted_at=None,
                )

    def test_posted_entry_cannot_be_deleted_directly(self):

        with self.assertRaisesMessage(
            IntegrityError,
            "Finalized journal entries cannot be deleted.",
        ):
            with transaction.atomic():
                JournalEntry.objects.filter(
                    pk=self.entry.pk
                )._raw_delete("default")

        self.assertTrue(
            JournalEntry.objects.filter(
                pk=self.entry.pk
            ).exists()
        )

    def test_posted_line_cannot_be_inserted(self):

        with self.assertRaisesMessage(
            IntegrityError,
            "Lines of finalized journal entries cannot be modified.",
        ):
            with transaction.atomic():
                JournalEntryLine.objects.create(
                    journal_entry=self.entry,
                    account=self.cash,
                    line_number=3,
                    debit=Decimal("100"),
                    credit=Decimal("0"),
                )

        self.assertEqual(
            self.entry.lines.count(),
            2,
        )

    def test_posted_line_cannot_be_updated(self):

        line = self.entry.lines.get(line_number=1)

        with self.assertRaisesMessage(
            IntegrityError,
            "Lines of finalized journal entries cannot be modified.",
        ):
            with transaction.atomic():
                JournalEntryLine.objects.filter(
                    pk=line.pk
                ).update(debit=Decimal("2000"))

        line.refresh_from_db()

        self.assertEqual(
            line.debit,
            Decimal("1000"),
        )

    def test_posted_line_cannot_be_deleted(self):

        line = self.entry.lines.get(line_number=1)

        with self.assertRaisesMessage(
            IntegrityError,
            "Lines of finalized journal entries cannot be modified.",
        ):
            with transaction.atomic():
                line.delete()

        self.assertEqual(
            self.entry.lines.count(),
            2,
        )

    def test_posted_entry_cannot_be_reversed_directly(self):

        with self.assertRaisesMessage(
            IntegrityError,
            "A valid posted reversal entry is required.",
        ):
            with transaction.atomic():
                JournalEntry.objects.filter(
                    pk=self.entry.pk
                ).update(
                    status=JournalEntry.Status.REVERSED
                )

        self.entry.refresh_from_db()

        self.assertEqual(
            self.entry.status,
            JournalEntry.Status.POSTED,
        )

    def test_reversed_entry_cannot_be_modified(self):

        reverse_journal_entry(
            user=self.owner,
            entry_id=self.entry.pk,
            reason="Protection test reversal",
        )

        with self.assertRaisesMessage(
            IntegrityError,
            "Reversed journal entries cannot be modified.",
        ):
            with transaction.atomic():
                JournalEntry.objects.filter(
                    pk=self.entry.pk
                ).update(description="Changed")

    def test_reversed_entry_lines_cannot_be_modified(self):

        reverse_journal_entry(
            user=self.owner,
            entry_id=self.entry.pk,
            reason="Protection test reversal",
        )

        with self.assertRaisesMessage(
            IntegrityError,
            "Lines of finalized journal entries cannot be modified.",
        ):
            with transaction.atomic():
                self.entry.lines.filter(
                    line_number=1
                ).update(debit=Decimal("2000"))

    def test_bulk_create_cannot_bypass_line_protection(self):

        with self.assertRaisesMessage(
            IntegrityError,
            "Lines of finalized journal entries cannot be modified.",
        ):
            with transaction.atomic():
                JournalEntryLine.objects.bulk_create([
                    JournalEntryLine(
                        journal_entry=self.entry,
                        account=self.cash,
                        line_number=3,
                        debit=Decimal("100"),
                        credit=Decimal("0"),
                    ),
                    JournalEntryLine(
                        journal_entry=self.entry,
                        account=self.capital,
                        line_number=4,
                        debit=Decimal("0"),
                        credit=Decimal("100"),
                    ),
                ])

        self.assertEqual(
            self.entry.lines.count(),
            2,
        )


class PostingProtectionTests(ProtectionFixtures, TestCase):

    def setUp(self):

        super().setUp()

        self.draft = JournalEntry.objects.create(
            entry_number="TEST-DRAFT-001",
            entry_date=timezone.localdate(),
            description="Direct database posting test",
            created_by=self.owner,
            status=JournalEntry.Status.DRAFT,
        )

    def add_line(
        self,
        account,
        debit,
        credit,
        line_number,
    ):

        return JournalEntryLine.objects.create(
            journal_entry=self.draft,
            account=account,
            line_number=line_number,
            debit=Decimal(str(debit)),
            credit=Decimal(str(credit)),
        )

    def add_balanced_lines(self):

        self.add_line(
            self.cash, "1000", "0", 1
        )

        self.add_line(
            self.capital, "0", "1000", 2
        )

    def post_directly(self):

        JournalEntry.objects.filter(
            pk=self.draft.pk
        ).update(
            status=JournalEntry.Status.POSTED,
            posted_by=self.owner,
            posted_at=timezone.now(),
        )

        self.draft.refresh_from_db()

    def assert_posting_rejected(self, message):

        with self.assertRaisesMessage(
            IntegrityError,
            message,
        ):

            with transaction.atomic():

                self.post_directly()

        self.draft.refresh_from_db()

        self.assertEqual(
            self.draft.status,
            JournalEntry.Status.DRAFT,
        )

        self.assertIsNone(self.draft.posted_by)
        self.assertIsNone(self.draft.posted_at)

    def test_empty_journal_rejected(self):

        self.assert_posting_rejected(
            "A posted journal entry requires at least two lines."
        )

    def test_single_line_journal_rejected(self):

        self.add_line(
            self.cash, "1000", "0", 1
        )

        self.assert_posting_rejected(
            "A posted journal entry requires at least two lines."
        )

    def test_unbalanced_journal_rejected(self):

        self.add_line(
            self.cash, "1000", "0", 1
        )

        self.add_line(
            self.capital, "0", "900", 2
        )

        self.assert_posting_rejected(
            "Journal entry must balance in every currency."
        )

    def test_inactive_account_rejected(self):

        self.add_balanced_lines()

        Account.objects.filter(
            pk=self.cash.pk
        ).update(is_active=False)

        self.assert_posting_rejected(
            "Journal contains inactive or non-postable accounts or currencies."
        )

    def test_non_postable_account_rejected(self):

        account = Account.objects.create(
            code="TEST-NONPOSTABLE",
            name_en="Non-postable",
            name_fa="Non-postable",
            account_type=Account.AccountType.ASSET,
            currency=self.afn,
            is_postable=False,
        )

        self.add_line(
            account, "1000", "0", 1
        )

        self.add_line(
            self.capital, "0", "1000", 2
        )

        self.assert_posting_rejected(
            "Journal contains inactive or non-postable accounts or currencies."
        )

    def test_inactive_currency_rejected(self):

        self.add_balanced_lines()

        Currency.objects.filter(
            pk=self.afn.pk
        ).update(is_active=False)

        self.assert_posting_rejected(
            "Journal contains inactive or non-postable accounts or currencies."
        )

    def test_invalid_currency_precision_rejected(self):

        self.add_line(
            self.cash, "1000.001", "0", 1
        )

        self.add_line(
            self.capital, "0", "1000.001", 2
        )

        self.assert_posting_rejected(
            "Journal amounts exceed currency precision."
        )

    def test_cross_currency_imbalance_rejected(self):

        usd = Currency.objects.create(
            code="USD",
            name_en="US Dollar",
            name_fa="US Dollar",
            decimal_places=2,
        )

        usd_account = Account.objects.create(
            code="TEST-USD-CAPITAL",
            name_en="USD Capital",
            name_fa="USD Capital",
            account_type=Account.AccountType.EQUITY,
            currency=usd,
            is_postable=True,
        )

        self.add_line(
            self.cash, "1000", "0", 1
        )

        self.add_line(
            usd_account, "0", "1000", 2
        )

        self.assert_posting_rejected(
            "Journal entry must balance in every currency."
        )

    def test_valid_balanced_journal_accepted(self):

        self.add_balanced_lines()

        self.post_directly()

        self.assertEqual(
            self.draft.status,
            JournalEntry.Status.POSTED,
        )

        self.assertEqual(
            self.draft.posted_by,
            self.owner,
        )

        self.assertIsNotNone(self.draft.posted_at)

    def test_failed_posting_preserves_draft_lines(self):

        self.add_line(
            self.cash, "1000", "0", 1
        )

        self.add_line(
            self.capital, "0", "500", 2
        )

        self.assert_posting_rejected(
            "Journal entry must balance in every currency."
        )

        self.assertEqual(
            self.draft.lines.count(),
            2,
        )

        self.assertEqual(
            self.draft.lines.get(
                line_number=1
            ).debit,
            Decimal("1000"),
        )

        self.assertEqual(
            self.draft.lines.get(
                line_number=2
            ).credit,
            Decimal("500"),
        )


class ReversalProtectionTests(ProtectionFixtures, TestCase):

    def create_reversal_draft(
        self,
        original=None,
        entry_date=None,
        amount="1000",
        debit_account=None,
        credit_account=None,
        add_lines=True,
    ):

        if original is None:
            original = self.entry

        if entry_date is None:
            entry_date = timezone.localdate()

        if debit_account is None:
            debit_account = self.capital

        if credit_account is None:
            credit_account = self.cash

        reversal = JournalEntry.objects.create(
            entry_number="TEST-REVERSAL-001",
            entry_date=entry_date,
            description="Direct reversal protection test",
            source_type=JournalEntry.SourceType.REVERSAL,
            reversal_of=original,
            created_by=self.owner,
            status=JournalEntry.Status.DRAFT,
        )

        if add_lines:

            JournalEntryLine.objects.bulk_create([
                JournalEntryLine(
                    journal_entry=reversal,
                    account=credit_account,
                    line_number=1,
                    debit=Decimal("0"),
                    credit=Decimal(amount),
                ),
                JournalEntryLine(
                    journal_entry=reversal,
                    account=debit_account,
                    line_number=2,
                    debit=Decimal(amount),
                    credit=Decimal("0"),
                ),
            ])

        return reversal

    def post_reversal_directly(self, reversal):

        JournalEntry.objects.filter(
            pk=reversal.pk
        ).update(
            status=JournalEntry.Status.POSTED,
            posted_by=self.owner,
            posted_at=timezone.now(),
        )

        reversal.refresh_from_db()

    def assert_reversal_rejected(
        self,
        reversal,
        message,
    ):

        with self.assertRaisesMessage(
            IntegrityError,
            message,
        ):
            with transaction.atomic():

                self.post_reversal_directly(
                    reversal
                )

        reversal.refresh_from_db()

        self.assertEqual(
            reversal.status,
            JournalEntry.Status.DRAFT,
        )

        self.assertIsNone(reversal.posted_at)
        self.assertIsNone(reversal.posted_by)

    def test_reversal_with_wrong_amount_rejected(self):

        reversal = self.create_reversal_draft(
            amount="900"
        )

        self.assert_reversal_rejected(
            reversal,
            "Reversal lines must exactly offset original lines.",
        )

    def test_reversal_with_wrong_account_rejected(self):

        other_account = Account.objects.create(
            code="TEST-OTHER-CASH",
            name_en="Other Cash",
            name_fa="Other Cash",
            account_type=Account.AccountType.ASSET,
            currency=self.afn,
            is_postable=True,
        )

        reversal = self.create_reversal_draft(
            credit_account=other_account,
        )

        self.assert_reversal_rejected(
            reversal,
            "Reversal lines must exactly offset original lines.",
        )

    def test_reversal_with_extra_lines_rejected(self):

        reversal = self.create_reversal_draft()

        JournalEntryLine.objects.bulk_create([
            JournalEntryLine(
                journal_entry=reversal,
                account=self.cash,
                line_number=3,
                debit=Decimal("100"),
                credit=Decimal("0"),
            ),
            JournalEntryLine(
                journal_entry=reversal,
                account=self.capital,
                line_number=4,
                debit=Decimal("0"),
                credit=Decimal("100"),
            ),
        ])

        self.assert_reversal_rejected(
            reversal,
            "Reversal lines must exactly offset original lines.",
        )

    def test_reversal_before_original_date_rejected(self):

        from datetime import timedelta

        reversal = self.create_reversal_draft(
            entry_date=(
                self.entry.entry_date
                - timedelta(days=1)
            )
        )

        self.assert_reversal_rejected(
            reversal,
            "Reversal date cannot precede original entry date.",
        )

    def test_reversal_of_draft_rejected(self):

        original = JournalEntry.objects.create(
            entry_number="TEST-ORIGINAL-DRAFT",
            entry_date=timezone.localdate(),
            description="Unposted original",
            created_by=self.owner,
            status=JournalEntry.Status.DRAFT,
        )

        reversal = self.create_reversal_draft(
            original=original,
        )

        self.assert_reversal_rejected(
            reversal,
            "Only posted journal entries can be reversed.",
        )

    def test_duplicate_reversal_rejected(self):

        reverse_journal_entry(
            user=self.owner,
            entry_id=self.entry.pk,
            reason="First reversal",
        )

        with self.assertRaises(IntegrityError):
            with transaction.atomic():

                self.create_reversal_draft()

        self.assertEqual(
            JournalEntry.objects.filter(
                reversal_of=self.entry
            ).count(),
            1,
        )

    def test_reversal_of_reversal_rejected(self):

        first_reversal = reverse_journal_entry(
            user=self.owner,
            entry_id=self.entry.pk,
            reason="First reversal",
        )

        reversal = self.create_reversal_draft(
            original=first_reversal,
            debit_account=self.cash,
            credit_account=self.capital,
        )

        self.assert_reversal_rejected(
            reversal,
            "Reversal entries cannot be reversed.",
        )

    def test_valid_direct_reversal_accepted(self):

        reversal = self.create_reversal_draft()

        with transaction.atomic():

            self.post_reversal_directly(
                reversal
            )

            JournalEntry.objects.filter(
                pk=self.entry.pk
            ).update(
                status=JournalEntry.Status.REVERSED
            )

        self.entry.refresh_from_db()

        self.assertEqual(
            reversal.status,
            JournalEntry.Status.POSTED,
        )

        self.assertEqual(
            self.entry.status,
            JournalEntry.Status.REVERSED,
        )


from django.test import TransactionTestCase


class ReversalCommitTests(
    ProtectionFixtures,
    TransactionTestCase,
):

    def create_and_post_reversal(self):

        reversal = JournalEntry.objects.create(
            entry_number="TEST-COMMIT-REVERSAL",
            entry_date=timezone.localdate(),
            description="Commit protection test",
            source_type=JournalEntry.SourceType.REVERSAL,
            reversal_of=self.entry,
            created_by=self.owner,
            status=JournalEntry.Status.DRAFT,
        )

        JournalEntryLine.objects.bulk_create([
            JournalEntryLine(
                journal_entry=reversal,
                account_id=line.account_id,
                line_number=line.line_number,
                debit=line.credit,
                credit=line.debit,
            )
            for line in self.entry.lines.all()
        ])

        JournalEntry.objects.filter(
            pk=reversal.pk
        ).update(
            status=JournalEntry.Status.POSTED,
            posted_by=self.owner,
            posted_at=timezone.now(),
        )

        return reversal

    def test_incomplete_reversal_commit_rejected(self):

        with self.assertRaisesMessage(
            IntegrityError,
            "Original entry must be reversed before commit.",
        ):
            with transaction.atomic():

                self.create_and_post_reversal()

        self.entry.refresh_from_db()

        self.assertEqual(
            self.entry.status,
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

    def test_complete_reversal_commit_accepted(self):

        with transaction.atomic():

            reversal = self.create_and_post_reversal()

            JournalEntry.objects.filter(
                pk=self.entry.pk
            ).update(
                status=JournalEntry.Status.REVERSED
            )

        self.entry.refresh_from_db()
        reversal.refresh_from_db()

        self.assertEqual(
            self.entry.status,
            JournalEntry.Status.REVERSED,
        )

        self.assertEqual(
            reversal.status,
            JournalEntry.Status.POSTED,
        )

        self.assertEqual(
            JournalEntry.objects.count(),
            2,
        )

        self.assertEqual(
            JournalEntryLine.objects.count(),
            4,
        )


class AccountStructureProtectionTests(
    ProtectionFixtures,
    TestCase,
):

    def create_account(self, code, **overrides):

        data = {
            "code": code,
            "name_en": code,
            "name_fa": code,
            "account_type": Account.AccountType.ASSET,
            "currency": self.afn,
            "is_postable": False,
            "is_system": False,
        }

        data.update(overrides)

        return Account.objects.create(**data)

    def assert_structure_change_rejected(
        self,
        account,
        **changes,
    ):

        with self.assertRaisesMessage(
            IntegrityError,
            "Account structure cannot be modified after use.",
        ):
            with transaction.atomic():

                Account.objects.filter(
                    pk=account.pk
                ).update(**changes)

    def test_used_account_code_protected(self):

        original_code = self.cash.code

        self.assert_structure_change_rejected(
            self.cash,
            code="CHANGED-CASH",
        )

        self.cash.refresh_from_db()

        self.assertEqual(
            self.cash.code,
            original_code,
        )

    def test_used_account_type_protected(self):

        self.assert_structure_change_rejected(
            self.cash,
            account_type=Account.AccountType.EXPENSE,
        )

        self.cash.refresh_from_db()

        self.assertEqual(
            self.cash.account_type,
            Account.AccountType.ASSET,
        )

    def test_used_account_currency_protected(self):

        usd = Currency.objects.create(
            code="USD",
            name_en="US Dollar",
            name_fa="US Dollar",
            decimal_places=2,
        )

        self.assert_structure_change_rejected(
            self.cash,
            currency=usd,
        )

        self.cash.refresh_from_db()

        self.assertEqual(
            self.cash.currency_id,
            self.afn.pk,
        )

    def test_used_account_postable_status_protected(self):

        self.assert_structure_change_rejected(
            self.cash,
            is_postable=False,
        )

        self.cash.refresh_from_db()

        self.assertTrue(self.cash.is_postable)

    def test_used_account_parent_protected(self):

        parent = self.create_account(
            "TEST-NEW-PARENT"
        )

        self.assert_structure_change_rejected(
            self.cash,
            parent=parent,
        )

        self.cash.refresh_from_db()

        self.assertIsNone(self.cash.parent_id)

    def test_used_account_deletion_rejected(self):

        with self.assertRaisesMessage(
            IntegrityError,
            "Accounts with journal lines cannot be deleted.",
        ):
            with transaction.atomic():

                Account.objects.filter(
                    pk=self.cash.pk
                )._raw_delete("default")

        self.assertTrue(
            Account.objects.filter(
                pk=self.cash.pk
            ).exists()
        )

    def test_system_account_deletion_rejected(self):

        account = self.create_account(
            "TEST-SYSTEM",
            is_system=True,
        )

        with self.assertRaisesMessage(
            IntegrityError,
            "System accounts cannot be deleted.",
        ):
            with transaction.atomic():

                Account.objects.filter(
                    pk=account.pk
                )._raw_delete("default")

        self.assertTrue(
            Account.objects.filter(
                pk=account.pk
            ).exists()
        )

    def test_postable_account_cannot_have_children(self):

        with self.assertRaisesMessage(
            IntegrityError,
            "Postable accounts cannot have children.",
        ):
            with transaction.atomic():

                self.create_account(
                    "TEST-INVALID-CHILD",
                    parent=self.cash,
                )

        self.assertFalse(
            Account.objects.filter(
                code="TEST-INVALID-CHILD"
            ).exists()
        )

    def test_parent_child_types_must_match(self):

        parent = self.create_account(
            "TEST-ASSET-PARENT"
        )

        with self.assertRaisesMessage(
            IntegrityError,
            "Parent and child account types must match.",
        ):
            with transaction.atomic():

                self.create_account(
                    "TEST-INVALID-TYPE",
                    parent=parent,
                    account_type=Account.AccountType.LIABILITY,
                )

    def test_account_cannot_be_own_parent(self):

        account = self.create_account(
            "TEST-SELF-PARENT"
        )

        with self.assertRaisesMessage(
            IntegrityError,
            "An account cannot be its own parent.",
        ):
            with transaction.atomic():

                Account.objects.filter(
                    pk=account.pk
                ).update(parent=account)

        account.refresh_from_db()

        self.assertIsNone(account.parent_id)

    def test_circular_hierarchy_rejected(self):

        root = self.create_account(
            "TEST-CYCLE-ROOT"
        )

        child = self.create_account(
            "TEST-CYCLE-CHILD",
            parent=root,
        )

        grandchild = self.create_account(
            "TEST-CYCLE-GRANDCHILD",
            parent=child,
        )

        with self.assertRaisesMessage(
            IntegrityError,
            "Account structure cannot be modified while it has children.",
        ):
            with transaction.atomic():

                Account.objects.filter(
                    pk=root.pk
                ).update(parent=grandchild)

        root.refresh_from_db()

        self.assertIsNone(root.parent_id)

    def test_used_account_name_can_be_changed(self):

        Account.objects.filter(
            pk=self.cash.pk
        ).update(
            name_en="Updated Cash Name"
        )

        self.cash.refresh_from_db()

        self.assertEqual(
            self.cash.name_en,
            "Updated Cash Name",
        )

    def test_used_account_can_be_deactivated(self):

        Account.objects.filter(
            pk=self.cash.pk
        ).update(is_active=False)

        self.cash.refresh_from_db()

        self.assertFalse(self.cash.is_active)

        self.assertTrue(
            self.entry.lines.filter(
                account=self.cash
            ).exists()
        )

    def test_unused_account_structure_can_be_changed(self):

        account = self.create_account(
            "TEST-UNUSED"
        )

        Account.objects.filter(
            pk=account.pk
        ).update(
            code="TEST-UNUSED-UPDATED",
            account_type=Account.AccountType.EXPENSE,
            is_postable=True,
        )

        account.refresh_from_db()

        self.assertEqual(
            account.code,
            "TEST-UNUSED-UPDATED",
        )

        self.assertEqual(
            account.account_type,
            Account.AccountType.EXPENSE,
        )

        self.assertTrue(account.is_postable)


class DatabaseConcurrencyProtectionTests(
    ProtectionFixtures,
    TransactionTestCase,
):

    def run_concurrently(self, operations):

        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        from django.db import close_old_connections, connections

        barrier = Barrier(len(operations))

        def worker(operation):

            close_old_connections()

            try:

                barrier.wait(timeout=15)

                with transaction.atomic():

                    operation()

                return "success"

            except IntegrityError:

                return "rejected"

            finally:

                connections.close_all()

        with ThreadPoolExecutor(
            max_workers=len(operations)
        ) as executor:

            futures = [
                executor.submit(worker, operation)
                for operation in operations
            ]

            return [
                future.result(timeout=60)
                for future in futures
            ]

    def test_concurrent_posted_entry_updates_rejected(self):

        entry_id = self.entry.pk

        def modify_entry():

            JournalEntry.objects.filter(
                pk=entry_id
            ).update(description="Invalid change")

        results = self.run_concurrently(
            [modify_entry] * 5
        )

        self.assertEqual(
            results.count("rejected"),
            5,
        )

        self.entry.refresh_from_db()

        self.assertEqual(
            self.entry.description,
            "Protection test",
        )

    def test_concurrent_posted_line_updates_rejected(self):

        line_id = self.entry.lines.get(
            line_number=1
        ).pk

        def modify_line():

            JournalEntryLine.objects.filter(
                pk=line_id
            ).update(
                debit=Decimal("9999")
            )

        results = self.run_concurrently(
            [modify_line] * 5
        )

        self.assertEqual(
            results.count("rejected"),
            5,
        )

        line = JournalEntryLine.objects.get(
            pk=line_id
        )

        self.assertEqual(
            line.debit,
            Decimal("1000"),
        )

    def test_concurrent_posted_line_inserts_rejected(self):

        entry_id = self.entry.pk
        account_id = self.cash.pk

        def insert_line():

            JournalEntryLine.objects.create(
                journal_entry_id=entry_id,
                account_id=account_id,
                line_number=3,
                debit=Decimal("100"),
                credit=Decimal("0"),
            )

        results = self.run_concurrently(
            [insert_line] * 5
        )

        self.assertEqual(
            results.count("rejected"),
            5,
        )

        self.assertEqual(
            self.entry.lines.count(),
            2,
        )

    def test_concurrent_used_account_changes_rejected(self):

        account_id = self.cash.pk

        def modify_account():

            Account.objects.filter(
                pk=account_id
            ).update(
                account_type=Account.AccountType.EXPENSE
            )

        results = self.run_concurrently(
            [modify_account] * 5
        )

        self.assertEqual(
            results.count("rejected"),
            5,
        )

        self.cash.refresh_from_db()

        self.assertEqual(
            self.cash.account_type,
            Account.AccountType.ASSET,
        )

    def test_concurrent_posting_and_line_update(self):

        draft = JournalEntry.objects.create(
            entry_number="TEST-CONCURRENT-DRAFT",
            entry_date=timezone.localdate(),
            description="Concurrent posting test",
            created_by=self.owner,
            status=JournalEntry.Status.DRAFT,
        )

        debit_line = JournalEntryLine.objects.create(
            journal_entry=draft,
            account=self.cash,
            line_number=1,
            debit=Decimal("1000"),
            credit=Decimal("0"),
        )

        JournalEntryLine.objects.create(
            journal_entry=draft,
            account=self.capital,
            line_number=2,
            debit=Decimal("0"),
            credit=Decimal("1000"),
        )

        def post_entry():

            JournalEntry.objects.filter(
                pk=draft.pk
            ).update(
                status=JournalEntry.Status.POSTED,
                posted_by_id=self.owner.pk,
                posted_at=timezone.now(),
            )

        def modify_line():

            JournalEntryLine.objects.filter(
                pk=debit_line.pk
            ).update(
                debit=Decimal("2000")
            )

        results = self.run_concurrently([
            post_entry,
            modify_line,
        ])

        self.assertEqual(
            results.count("success"),
            1,
        )

        self.assertEqual(
            results.count("rejected"),
            1,
        )

        draft.refresh_from_db()
        debit_line.refresh_from_db()

        if draft.status == JournalEntry.Status.POSTED:

            self.assertEqual(
                debit_line.debit,
                Decimal("1000"),
            )

            self.assertEqual(
                results,
                ["success", "rejected"],
            )

        else:

            self.assertEqual(
                draft.status,
                JournalEntry.Status.DRAFT,
            )

            self.assertEqual(
                debit_line.debit,
                Decimal("2000"),
            )

            self.assertEqual(
                results,
                ["rejected", "success"],
            )


class ReversalLineNumberProtectionTests(
    ProtectionFixtures,
    TestCase,
):

    def test_reversal_preserves_nonconsecutive_line_numbers(self):

        draft = JournalEntry.objects.create(
            entry_number="TEST-LINE-NUMBERS",
            entry_date=timezone.localdate(),
            description="Nonconsecutive line numbers",
            created_by=self.owner,
            status=JournalEntry.Status.DRAFT,
        )

        JournalEntryLine.objects.bulk_create([
            JournalEntryLine(
                journal_entry=draft,
                account=self.cash,
                line_number=3,
                debit=Decimal("1000"),
                credit=Decimal("0"),
            ),
            JournalEntryLine(
                journal_entry=draft,
                account=self.capital,
                line_number=7,
                debit=Decimal("0"),
                credit=Decimal("1000"),
            ),
        ])

        JournalEntry.objects.filter(
            pk=draft.pk
        ).update(
            status=JournalEntry.Status.POSTED,
            posted_by=self.owner,
            posted_at=timezone.now(),
        )

        reversal = reverse_journal_entry(
            user=self.owner,
            entry_id=draft.pk,
            reason="Line numbering regression test",
        )

        original_lines = list(
            draft.lines.order_by("line_number")
        )

        reversal_lines = list(
            reversal.lines.order_by("line_number")
        )

        self.assertEqual(
            len(reversal_lines),
            2,
        )

        self.assertEqual(
            [line.line_number for line in reversal_lines],
            [3, 7],
        )

        for original, reversed_line in zip(
            original_lines,
            reversal_lines,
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

        draft.refresh_from_db()

        self.assertEqual(
            draft.status,
            JournalEntry.Status.REVERSED,
        )

        self.assertEqual(
            reversal.status,
            JournalEntry.Status.POSTED,
        )


class JournalReferenceProtectionTests(
    ProtectionFixtures,
    TransactionTestCase,
):

    def create_draft(self):

        return JournalEntry.objects.create(
            entry_number="TEST-REFERENCE-DRAFT",
            entry_date=timezone.localdate(),
            description="Reference protection test",
            created_by=self.owner,
            status=JournalEntry.Status.DRAFT,
        )

    def add_lines(self, draft, debit_account_id):

        JournalEntryLine.objects.bulk_create([
            JournalEntryLine(
                journal_entry=draft,
                account_id=debit_account_id,
                line_number=1,
                debit=Decimal("1000"),
                credit=Decimal("0"),
            ),
            JournalEntryLine(
                journal_entry=draft,
                account=self.capital,
                line_number=2,
                debit=Decimal("0"),
                credit=Decimal("1000"),
            ),
        ])

    def post_directly(self, draft):

        JournalEntry.objects.filter(
            pk=draft.pk
        ).update(
            status=JournalEntry.Status.POSTED,
            posted_by=self.owner,
            posted_at=timezone.now(),
        )

    def test_missing_account_rejected_before_commit(self):

        draft = self.create_draft()

        missing_id = (
            Account.objects.order_by("-pk")
            .first().pk + 100000
        )

        with transaction.atomic():

            self.add_lines(draft, missing_id)

            with self.assertRaisesMessage(
                IntegrityError,
                "Journal contains a missing account.",
            ):
                with transaction.atomic():

                    self.post_directly(draft)

            draft.refresh_from_db()

            self.assertEqual(
                draft.status,
                JournalEntry.Status.DRAFT,
            )

            draft.lines.all().delete()

        self.assertEqual(draft.lines.count(), 0)

    def test_missing_currency_rejected_before_commit(self):

        draft = self.create_draft()

        missing_id = (
            Currency.objects.order_by("-pk")
            .first().pk + 100000
        )

        with transaction.atomic():

            account = Account.objects.create(
                code="TEST-MISSING-CURRENCY",
                name_en="Missing Currency",
                name_fa="Missing Currency",
                account_type=Account.AccountType.ASSET,
                currency_id=missing_id,
                is_postable=True,
            )

            self.add_lines(draft, account.pk)

            with self.assertRaisesMessage(
                IntegrityError,
                "Journal contains a missing currency.",
            ):
                with transaction.atomic():

                    self.post_directly(draft)

            draft.refresh_from_db()

            self.assertEqual(
                draft.status,
                JournalEntry.Status.DRAFT,
            )

            draft.lines.all().delete()

            account.delete()

    def test_account_without_currency_rejected(self):

        draft = self.create_draft()

        account = Account.objects.create(
            code="TEST-NO-CURRENCY",
            name_en="No Currency",
            name_fa="No Currency",
            account_type=Account.AccountType.ASSET,
            currency=None,
            is_postable=False,
        )

        self.add_lines(draft, account.pk)

        with self.assertRaisesMessage(
            IntegrityError,
            "Journal contains a missing currency.",
        ):
            with transaction.atomic():

                self.post_directly(draft)

        draft.refresh_from_db()

        self.assertEqual(
            draft.status,
            JournalEntry.Status.DRAFT,
        )

    def test_valid_references_allow_posting(self):

        draft = self.create_draft()

        with transaction.atomic():

            self.add_lines(draft, self.cash.pk)

            self.post_directly(draft)

        draft.refresh_from_db()

        self.assertEqual(
            draft.status,
            JournalEntry.Status.POSTED,
        )

        self.assertEqual(
            draft.lines.count(),
            2,
        )

        self.assertEqual(
            draft.posted_by,
            self.owner,
        )


class CurrencyStructureProtectionTests(
    ProtectionFixtures,
    TestCase,
):

    def create_unused_currency(self):

        return Currency.objects.create(
            code="EUR",
            name_en="Euro",
            name_fa="Euro",
            decimal_places=2,
        )

    def assert_currency_change_rejected(
        self,
        currency,
        **changes,
    ):

        with self.assertRaisesMessage(
            IntegrityError,
            "Currency structure cannot be modified after use.",
        ):
            with transaction.atomic():

                Currency.objects.filter(
                    pk=currency.pk
                ).update(**changes)

    def test_used_currency_code_protected(self):

        self.assert_currency_change_rejected(
            self.afn,
            code="EUR",
        )

        self.afn.refresh_from_db()

        self.assertEqual(
            self.afn.code,
            "AFN",
        )

    def test_used_currency_precision_cannot_decrease(self):

        self.assert_currency_change_rejected(
            self.afn,
            decimal_places=0,
        )

        self.afn.refresh_from_db()

        self.assertEqual(
            self.afn.decimal_places,
            2,
        )

    def test_used_currency_precision_cannot_increase(self):

        self.assert_currency_change_rejected(
            self.afn,
            decimal_places=4,
        )

        self.afn.refresh_from_db()

        self.assertEqual(
            self.afn.decimal_places,
            2,
        )

    def test_used_currency_id_protected(self):

        original_id = self.afn.pk

        self.assert_currency_change_rejected(
            self.afn,
            id=original_id + 100000,
        )

        self.assertTrue(
            Currency.objects.filter(
                pk=original_id
            ).exists()
        )

    def test_currency_with_exchange_rate_protected(self):

        from apps.currencies.models import ExchangeRate

        currency = self.create_unused_currency()

        ExchangeRate.objects.create(
            base_currency=currency,
            quote_currency=self.afn,
            unit_quantity=1,
            buy_rate=Decimal("80.00"),
            sell_rate=Decimal("81.00"),
            effective_at=timezone.now(),
            created_by=self.owner,
        )

        self.assertFalse(
            Account.objects.filter(
                currency=currency
            ).exists()
        )

        self.assert_currency_change_rejected(
            currency,
            code="GBP",
        )

        self.assert_currency_change_rejected(
            currency,
            decimal_places=4,
        )

        currency.refresh_from_db()

        self.assertEqual(currency.code, "EUR")
        self.assertEqual(currency.decimal_places, 2)

    def test_used_currency_name_can_be_changed(self):

        Currency.objects.filter(
            pk=self.afn.pk
        ).update(
            name_en="Afghan Afghani"
        )

        self.afn.refresh_from_db()

        self.assertEqual(
            self.afn.name_en,
            "Afghan Afghani",
        )

    def test_used_currency_symbol_can_be_changed(self):

        Currency.objects.filter(
            pk=self.afn.pk
        ).update(symbol="AFN")

        self.afn.refresh_from_db()

        self.assertEqual(
            self.afn.symbol,
            "AFN",
        )

    def test_used_currency_can_be_deactivated(self):

        Currency.objects.filter(
            pk=self.afn.pk
        ).update(is_active=False)

        self.afn.refresh_from_db()

        self.assertFalse(
            self.afn.is_active
        )

        self.assertEqual(
            self.entry.lines.count(),
            2,
        )

        self.assertTrue(
            Account.objects.filter(
                currency=self.afn
            ).exists()
        )

    def test_unused_currency_code_can_be_changed(self):

        currency = self.create_unused_currency()

        Currency.objects.filter(
            pk=currency.pk
        ).update(code="GBP")

        currency.refresh_from_db()

        self.assertEqual(
            currency.code,
            "GBP",
        )

    def test_unused_currency_precision_can_be_changed(self):

        currency = self.create_unused_currency()

        Currency.objects.filter(
            pk=currency.pk
        ).update(decimal_places=4)

        currency.refresh_from_db()

        self.assertEqual(
            currency.decimal_places,
            4,
        )


class JournalLineMovementProtectionTests(
    ProtectionFixtures,
    TestCase,
):

    def create_draft(self, number):

        return JournalEntry.objects.create(
            entry_number=number,
            entry_date=timezone.localdate(),
            description="Line movement test",
            created_by=self.owner,
            status=JournalEntry.Status.DRAFT,
        )

    def create_draft_line(self, draft):

        return JournalEntryLine.objects.create(
            journal_entry=draft,
            account=self.cash,
            line_number=3,
            debit=Decimal("100"),
            credit=Decimal("0"),
        )

    def assert_movement_rejected(
        self,
        line,
        destination,
    ):

        original_entry_id = line.journal_entry_id

        with self.assertRaisesMessage(
            IntegrityError,
            "Lines of finalized journal entries cannot be modified.",
        ):
            with transaction.atomic():

                JournalEntryLine.objects.filter(
                    pk=line.pk
                ).update(
                    journal_entry=destination
                )

        line.refresh_from_db()

        self.assertEqual(
            line.journal_entry_id,
            original_entry_id,
        )

    def test_draft_to_draft_movement_allowed(self):

        first = self.create_draft(
            "TEST-MOVE-DRAFT-001"
        )

        second = self.create_draft(
            "TEST-MOVE-DRAFT-002"
        )

        line = self.create_draft_line(first)

        JournalEntryLine.objects.filter(
            pk=line.pk
        ).update(
            journal_entry=second
        )

        line.refresh_from_db()

        self.assertEqual(
            line.journal_entry_id,
            second.pk,
        )

        self.assertEqual(first.lines.count(), 0)
        self.assertEqual(second.lines.count(), 1)

    def test_draft_to_posted_movement_rejected(self):

        draft = self.create_draft(
            "TEST-MOVE-DRAFT-001"
        )

        line = self.create_draft_line(draft)

        self.assert_movement_rejected(
            line,
            self.entry,
        )

    def test_posted_to_draft_movement_rejected(self):

        draft = self.create_draft(
            "TEST-MOVE-DRAFT-001"
        )

        line = self.entry.lines.get(
            line_number=1
        )

        self.assert_movement_rejected(
            line,
            draft,
        )

    def test_posted_to_posted_movement_rejected(self):

        second = post_journal_entry(
            user=self.owner,
            description="Second posted entry",
            source_reference="MOVE-POSTED-002",
            lines=[
                {
                    "account_id": self.cash.pk,
                    "debit": "500",
                    "credit": "0",
                },
                {
                    "account_id": self.capital.pk,
                    "debit": "0",
                    "credit": "500",
                },
            ],
        )

        line = self.entry.lines.get(
            line_number=1
        )

        self.assert_movement_rejected(
            line,
            second,
        )

    def test_reversed_to_draft_movement_rejected(self):

        reverse_journal_entry(
            user=self.owner,
            entry_id=self.entry.pk,
            reason="Movement protection test",
        )

        self.entry.refresh_from_db()

        self.assertEqual(
            self.entry.status,
            JournalEntry.Status.REVERSED,
        )

        draft = self.create_draft(
            "TEST-MOVE-DRAFT-001"
        )

        line = self.entry.lines.get(
            line_number=1
        )

        self.assert_movement_rejected(
            line,
            draft,
        )

    def test_draft_to_reversed_movement_rejected(self):

        reverse_journal_entry(
            user=self.owner,
            entry_id=self.entry.pk,
            reason="Movement protection test",
        )

        self.entry.refresh_from_db()

        self.assertEqual(
            self.entry.status,
            JournalEntry.Status.REVERSED,
        )

        draft = self.create_draft(
            "TEST-MOVE-DRAFT-001"
        )

        line = self.create_draft_line(draft)

        self.assert_movement_rejected(
            line,
            self.entry,
        )

    def test_draft_line_can_be_updated(self):

        draft = self.create_draft(
            "TEST-MOVE-DRAFT-001"
        )

        line = self.create_draft_line(draft)

        JournalEntryLine.objects.filter(
            pk=line.pk
        ).update(
            debit=Decimal("250")
        )

        line.refresh_from_db()

        self.assertEqual(
            line.debit,
            Decimal("250"),
        )

    def test_draft_line_can_be_deleted(self):

        draft = self.create_draft(
            "TEST-MOVE-DRAFT-001"
        )

        line = self.create_draft_line(draft)

        line_id = line.pk

        line.delete()

        self.assertFalse(
            JournalEntryLine.objects.filter(
                pk=line_id
            ).exists()
        )

        self.assertEqual(
            draft.lines.count(),
            0,
        )


class NonFiniteAmountProtectionTests(
    ProtectionFixtures,
    TestCase,
):

    def create_draft(self):

        return JournalEntry.objects.create(
            entry_number="TEST-NONFINITE-DRAFT",
            entry_date=timezone.localdate(),
            description="Amount protection test",
            created_by=self.owner,
            status=JournalEntry.Status.DRAFT,
        )

    def insert_raw_line(
        self,
        draft,
        debit,
        credit,
        line_number=1,
    ):

        from django.db import connection

        with connection.cursor() as cursor:

            cursor.execute(
                """
                INSERT INTO accounting_journalentryline
                (
                    journal_entry_id,
                    account_id,
                    line_number,
                    debit,
                    credit,
                    description,
                    created_at
                )
                VALUES (
                    %s, %s, %s,
                    CAST(%s AS numeric),
                    CAST(%s AS numeric),
                    %s, NOW()
                )
                """,
                [
                    draft.pk,
                    self.cash.pk,
                    line_number,
                    debit,
                    credit,
                    "Raw amount test",
                ],
            )

    def post_directly(self, draft):

        JournalEntry.objects.filter(
            pk=draft.pk
        ).update(
            status=JournalEntry.Status.POSTED,
            posted_by=self.owner,
            posted_at=timezone.now(),
        )

    def assert_invalid_amount_rejected(
        self,
        debit,
        credit,
    ):

        from django.db import DataError

        draft = self.create_draft()

        with self.assertRaises(
            (IntegrityError, DataError)
        ):
            with transaction.atomic():

                self.insert_raw_line(
                    draft,
                    debit,
                    credit,
                )

                JournalEntryLine.objects.create(
                    journal_entry=draft,
                    account=self.capital,
                    line_number=2,
                    debit=Decimal("0"),
                    credit=Decimal("100"),
                )

                self.post_directly(draft)

        draft.refresh_from_db()

        self.assertEqual(
            draft.status,
            JournalEntry.Status.DRAFT,
        )

        self.assertEqual(
            draft.lines.count(),
            0,
        )

        self.assertIsNone(draft.posted_at)
        self.assertIsNone(draft.posted_by)

    def test_nan_debit_rejected(self):

        self.assert_invalid_amount_rejected(
            "NaN", "0"
        )

    def test_nan_credit_rejected(self):

        self.assert_invalid_amount_rejected(
            "0", "NaN"
        )

    def test_positive_infinity_rejected(self):

        self.assert_invalid_amount_rejected(
            "Infinity", "0"
        )

    def test_negative_infinity_rejected(self):

        self.assert_invalid_amount_rejected(
            "-Infinity", "0"
        )

    def test_negative_debit_rejected(self):

        self.assert_invalid_amount_rejected(
            "-100", "0"
        )

    def test_negative_credit_rejected(self):

        self.assert_invalid_amount_rejected(
            "0", "-100"
        )

    def test_both_zero_rejected(self):

        self.assert_invalid_amount_rejected(
            "0", "0"
        )

    def test_valid_finite_amount_accepted(self):

        draft = self.create_draft()

        with transaction.atomic():

            self.insert_raw_line(
                draft,
                "100.25",
                "0",
            )

            JournalEntryLine.objects.create(
                journal_entry=draft,
                account=self.capital,
                line_number=2,
                debit=Decimal("0"),
                credit=Decimal("100.25"),
            )

            self.post_directly(draft)

        draft.refresh_from_db()

        self.assertEqual(
            draft.status,
            JournalEntry.Status.POSTED,
        )

        self.assertEqual(
            draft.lines.count(),
            2,
        )

        self.assertEqual(
            draft.lines.get(
                line_number=1
            ).debit,
            Decimal("100.25"),
        )


class ConcurrentReferenceLockingTests(
    ProtectionFixtures,
    TransactionTestCase,
):

    def assert_concurrent_update_rejected(
        self,
        create_reference,
        update_structure,
        expected_message,
    ):

        from concurrent.futures import ThreadPoolExecutor
        from threading import Event
        from django.db import (
            connection,
            connections,
            close_old_connections,
        )

        reference_created = Event()
        update_started = Event()
        release_reference = Event()

        def reference_worker():

            close_old_connections()

            try:

                with transaction.atomic():

                    create_reference()

                    reference_created.set()

                    if not release_reference.wait(15):
                        raise RuntimeError(
                            "Reference release timed out."
                        )

                return "committed"

            finally:

                connections.close_all()

        def update_worker():

            close_old_connections()

            try:

                if not reference_created.wait(15):
                    raise RuntimeError(
                        "Reference creation timed out."
                    )

                try:

                    with transaction.atomic():

                        with connection.cursor() as cursor:

                            cursor.execute(
                                "SET LOCAL lock_timeout = '10s'"
                            )

                        update_started.set()

                        update_structure()

                    return "updated"

                except IntegrityError as exc:

                    if expected_message not in str(exc):
                        raise

                    return "rejected"

            finally:

                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as executor:

            first = executor.submit(reference_worker)

            second = executor.submit(update_worker)

            try:

                self.assertTrue(
                    reference_created.wait(15)
                )

                self.assertTrue(
                    update_started.wait(15)
                )

                from concurrent.futures import TimeoutError

                with self.assertRaises(TimeoutError):

                    second.result(timeout=0.5)

            finally:

                release_reference.set()

            self.assertEqual(
                first.result(timeout=30),
                "committed",
            )

            self.assertEqual(
                second.result(timeout=30),
                "rejected",
            )

    def create_unused_account(self):

        return Account.objects.create(
            code="TEST-CONCURRENT-ACCOUNT",
            name_en="Concurrent Account",
            name_fa="Concurrent Account",
            account_type=Account.AccountType.ASSET,
            currency=self.afn,
            is_postable=True,
            is_system=False,
        )

    def create_unused_currency(self):

        return Currency.objects.create(
            code="GBP",
            name_en="British Pound",
            name_fa="British Pound",
            decimal_places=2,
        )

    def create_draft(self):

        return JournalEntry.objects.create(
            entry_number="TEST-CONCURRENT-REFERENCE",
            entry_date=timezone.localdate(),
            description="Concurrent reference test",
            created_by=self.owner,
            status=JournalEntry.Status.DRAFT,
        )

    def test_line_creation_blocks_account_type_change(self):

        account = self.create_unused_account()

        draft = self.create_draft()

        def create_reference():

            JournalEntryLine.objects.create(
                journal_entry_id=draft.pk,
                account_id=account.pk,
                line_number=1,
                debit=Decimal("100"),
                credit=Decimal("0"),
            )

        def update_structure():

            Account.objects.filter(
                pk=account.pk
            ).update(
                account_type=Account.AccountType.EXPENSE
            )

        self.assert_concurrent_update_rejected(
            create_reference,
            update_structure,
            "Account structure cannot be modified after use.",
        )

        account.refresh_from_db()

        self.assertEqual(
            account.account_type,
            Account.AccountType.ASSET,
        )

        self.assertEqual(draft.lines.count(), 1)

    def test_account_creation_blocks_currency_code_change(self):

        currency = self.create_unused_currency()

        def create_reference():

            Account.objects.create(
                code="TEST-CONCURRENT-GBP",
                name_en="GBP Account",
                name_fa="GBP Account",
                account_type=Account.AccountType.ASSET,
                currency_id=currency.pk,
                is_postable=True,
            )

        def update_structure():

            Currency.objects.filter(
                pk=currency.pk
            ).update(code="CAD")

        self.assert_concurrent_update_rejected(
            create_reference,
            update_structure,
            "Currency structure cannot be modified after use.",
        )

        currency.refresh_from_db()

        self.assertEqual(currency.code, "GBP")

    def test_account_creation_blocks_precision_change(self):

        currency = self.create_unused_currency()

        def create_reference():

            Account.objects.create(
                code="TEST-CONCURRENT-PRECISION",
                name_en="Precision Account",
                name_fa="Precision Account",
                account_type=Account.AccountType.ASSET,
                currency_id=currency.pk,
                is_postable=True,
            )

        def update_structure():

            Currency.objects.filter(
                pk=currency.pk
            ).update(decimal_places=4)

        self.assert_concurrent_update_rejected(
            create_reference,
            update_structure,
            "Currency structure cannot be modified after use.",
        )

        currency.refresh_from_db()

        self.assertEqual(currency.decimal_places, 2)

    def test_rate_creation_blocks_currency_code_change(self):

        from apps.currencies.models import ExchangeRate

        currency = self.create_unused_currency()

        def create_reference():

            ExchangeRate.objects.create(
                base_currency_id=currency.pk,
                quote_currency_id=self.afn.pk,
                unit_quantity=1,
                buy_rate=Decimal("90"),
                sell_rate=Decimal("91"),
                effective_at=timezone.now(),
                created_by_id=self.owner.pk,
            )

        def update_structure():

            Currency.objects.filter(
                pk=currency.pk
            ).update(code="CAD")

        self.assert_concurrent_update_rejected(
            create_reference,
            update_structure,
            "Currency structure cannot be modified after use.",
        )

        currency.refresh_from_db()

        self.assertEqual(currency.code, "GBP")

        self.assertEqual(
            ExchangeRate.objects.filter(
                base_currency=currency
            ).count(),
            1,
        )


class ConcurrentPostingLockRegressionTests(
    ProtectionFixtures,
    TransactionTestCase,
):

    def test_independent_entries_with_shared_accounts_can_post(self):

        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier

        from django.db import (
            close_old_connections,
            connections,
            connection,
        )

        from apps.accounting.services.balances import (
            get_account_balance,
        )

        second_owner = User.objects.create_user(
            username="concurrent_posting_owner",
            role="owner",
        )

        draft_a = JournalEntry.objects.create(
            entry_number="TEST-LOCK-POST-A",
            entry_date=timezone.localdate(),
            description="Concurrent posting A",
            created_by=self.owner,
            status=JournalEntry.Status.DRAFT,
        )

        draft_b = JournalEntry.objects.create(
            entry_number="TEST-LOCK-POST-B",
            entry_date=timezone.localdate(),
            description="Concurrent posting B",
            created_by=second_owner,
            status=JournalEntry.Status.DRAFT,
        )

        cash_id = self.cash.pk
        capital_id = self.capital.pk

        barrier = Barrier(2)

        def worker(entry_id, user_id, amount):

            close_old_connections()

            try:

                with transaction.atomic():

                    with connection.cursor() as cursor:

                        cursor.execute(
                            "SET LOCAL lock_timeout = '10s'"
                        )

                        cursor.execute(
                            "SET LOCAL statement_timeout = '20s'"
                        )

                    JournalEntryLine.objects.create(
                        journal_entry_id=entry_id,
                        account_id=cash_id,
                        line_number=1,
                        debit=amount,
                        credit=Decimal("0"),
                    )

                    JournalEntryLine.objects.create(
                        journal_entry_id=entry_id,
                        account_id=capital_id,
                        line_number=2,
                        debit=Decimal("0"),
                        credit=amount,
                    )

                    barrier.wait(timeout=15)

                    updated = JournalEntry.objects.filter(
                        pk=entry_id
                    ).update(
                        status=JournalEntry.Status.POSTED,
                        posted_by_id=user_id,
                        posted_at=timezone.now(),
                    )

                    if updated != 1:
                        raise RuntimeError(
                            "Expected one updated journal."
                        )

                return entry_id

            finally:

                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as executor:

            future_a = executor.submit(
                worker,
                draft_a.pk,
                self.owner.pk,
                Decimal("500"),
            )

            future_b = executor.submit(
                worker,
                draft_b.pk,
                second_owner.pk,
                Decimal("700"),
            )

            results = [
                future_a.result(timeout=60),
                future_b.result(timeout=60),
            ]

        self.assertCountEqual(
            results,
            [draft_a.pk, draft_b.pk],
        )

        draft_a.refresh_from_db()
        draft_b.refresh_from_db()

        self.assertEqual(
            draft_a.status,
            JournalEntry.Status.POSTED,
        )

        self.assertEqual(
            draft_b.status,
            JournalEntry.Status.POSTED,
        )

        self.assertEqual(draft_a.lines.count(), 2)
        self.assertEqual(draft_b.lines.count(), 2)

        self.assertEqual(
            get_account_balance(account_id=cash_id),
            Decimal("2200"),
        )

        self.assertEqual(
            get_account_balance(account_id=capital_id),
            Decimal("2200"),
        )
