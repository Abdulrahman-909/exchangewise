from django.db import IntegrityError, transaction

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

from .models import CashRegister, CashRegisterAccount
from .test_models import TreasuryFixtures


class MappingHistoryProtectionTests(TreasuryFixtures):

    @classmethod
    def setUpTestData(cls):

        super().setUpTestData()

        cls.configuration_register = CashRegister.objects.create(
            code="MAPPING-HISTORY",
            name_en="Mapping History Register",
            name_fa="Mapping History Register",
        )

        cls.unmanaged_cash = Account.objects.create(
            code="TEST-UNMANAGED-AFN",
            name_en="Unmanaged Cash",
            name_fa="Unmanaged Cash",
            account_type="asset",
            currency=cls.afn,
            is_postable=True,
        )

    def create_mapping(self, **overrides):

        data = {
            "register": self.configuration_register,
            "currency": self.afn,
            "account": self.unmanaged_cash,
        }

        data.update(overrides)

        return CashRegisterAccount.objects.create(
            **data
        )

    def post_manual_journal(self):

        return post_journal_entry(
            user=self.owner,
            description="Mapping history test",
            source_type="manual",
            source_reference="MAPPING-HISTORY-001",
            entry_date=self.today,
            lines=[
                {
                    "account_id": self.unmanaged_cash.pk,
                    "debit": "1000.00",
                },
                {
                    "account_id": self.capital.pk,
                    "credit": "1000.00",
                },
            ],
        )

    def assert_mapping_rejected(self, **overrides):

        with self.assertRaisesMessage(
            IntegrityError,
            "Accounts with finalized journal history "
            "cannot be mapped to cash registers.",
        ):

            with transaction.atomic():

                self.create_mapping(**overrides)

    def test_unused_account_can_be_mapped(self):

        mapping = self.create_mapping()

        self.assertIsNotNone(mapping.pk)

        self.assertEqual(
            mapping.account_id,
            self.unmanaged_cash.pk,
        )

        self.assertTrue(mapping.is_active)

    def test_posted_account_cannot_be_mapped(self):

        journal = self.post_manual_journal()

        self.assertEqual(journal.status, "posted")

        self.assert_mapping_rejected()

    def test_reversed_account_cannot_be_mapped(self):

        journal = self.post_manual_journal()

        reverse_journal_entry(
            user=self.owner,
            entry_id=journal.pk,
            reason="Mapping history reversal test",
            reversal_date=self.today,
        )

        journal.refresh_from_db()

        self.assertEqual(
            journal.status,
            "reversed",
        )

        self.assert_mapping_rejected()

    def test_inactive_mapping_cannot_bypass_history(self):

        self.post_manual_journal()

        self.assert_mapping_rejected(
            is_active=False,
        )

    def test_rejected_mapping_preserves_journal(self):

        journal = self.post_manual_journal()

        original_number = journal.entry_number

        original_lines = list(
            journal.lines.order_by("line_number")
            .values_list(
                "account_id",
                "debit",
                "credit",
            )
        )

        self.assert_mapping_rejected()

        journal.refresh_from_db()

        self.assertEqual(
            journal.status,
            "posted",
        )

        self.assertEqual(
            journal.entry_number,
            original_number,
        )

        self.assertEqual(
            list(
                journal.lines.order_by("line_number")
                .values_list(
                    "account_id",
                    "debit",
                    "credit",
                )
            ),
            original_lines,
        )

    def test_rejected_mapping_creates_no_record(self):

        self.post_manual_journal()

        original_count = (
            CashRegisterAccount.objects.count()
        )

        self.assert_mapping_rejected()

        self.assertEqual(
            CashRegisterAccount.objects.count(),
            original_count,
        )

        self.assertFalse(
            CashRegisterAccount.objects.filter(
                account=self.unmanaged_cash,
            ).exists()
        )

    def test_existing_mapping_can_be_updated(self):

        with self.rollback_test_operation():

            self.prepare_test_opening_counts()

            movement = self.make_transaction()
            movement.save(force_insert=True)

            self.close_balanced_test_session()

            self.assertEqual(self.session.status, "closed")

            self.register_account.is_active = False

            self.register_account.save(
                update_fields=["is_active"],
            )

            self.register_account.refresh_from_db()

            self.assertFalse(
                self.register_account.is_active
            )

    def test_mapping_blocks_later_manual_posting(self):

        self.create_mapping()

        with self.assertRaisesMessage(
            IntegrityError,
            "Managed cash accounts require treasury posting.",
        ):

            with transaction.atomic():

                self.post_manual_journal()

        self.assertFalse(
            JournalEntry.objects.filter(
                source_reference="MAPPING-HISTORY-001",
            ).exists()
        )

        self.assertFalse(
            JournalEntryLine.objects.filter(
                account=self.unmanaged_cash,
            ).exists()
        )
