from django.db import IntegrityError, transaction

from apps.accounting.models import Account, JournalEntry

from .models import CashRegisterAccount
from .test_models import TreasuryFixtures


class DirectPostingProtectionTests(TreasuryFixtures):

    def assert_source_rejected(self, source_type):

        with self.assertRaisesMessage(
            IntegrityError,
            "Managed cash accounts require treasury posting.",
        ):
            with transaction.atomic():

                self.make_journal(
                    source_type=source_type,
                )

        self.assertFalse(
            JournalEntry.objects.filter(
                source_reference="TREASURY-TEST-001",
            ).exists()
        )

    def test_manual_posting_rejected(self):

        self.assert_source_rejected("manual")

    def test_opening_posting_rejected(self):

        self.assert_source_rejected("opening")

    def test_exchange_posting_rejected(self):

        self.assert_source_rejected("exchange")

    def test_remittance_posting_rejected(self):

        self.assert_source_rejected("remittance")

    def test_customer_posting_rejected(self):

        self.assert_source_rejected("customer")

    def test_partner_posting_rejected(self):

        self.assert_source_rejected("partner")

    def test_expense_posting_rejected(self):

        self.assert_source_rejected("expense")

    def test_settlement_posting_rejected(self):

        self.assert_source_rejected("settlement")

    def test_inactive_mapping_still_protected(self):

        self.close_balanced_test_session()

        self.assertEqual(self.session.status, "closed")

        CashRegisterAccount.objects.filter(
            pk=self.register_account.pk,
        ).update(is_active=False)

        self.assert_source_rejected("manual")

    def test_unmanaged_account_posting_allowed(self):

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

        self.assertEqual(journal.status, "posted")

    def test_valid_treasury_posting_allowed(self):

        self.prepare_test_opening_counts()

        with transaction.atomic():

            journal = self.make_journal()

            movement = self.make_transaction(
                journal_entry=journal,
            )

            movement.save()

        self.assertEqual(journal.status, "posted")

        self.assertEqual(
            movement.journal_entry_id,
            journal.pk,
        )
