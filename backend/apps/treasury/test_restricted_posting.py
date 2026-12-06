from datetime import timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.db import transaction

from apps.accounting.models import JournalEntry

from apps.accounting.services.posting import (
    post_journal_entry,
)

from apps.accounting.services.exceptions import (
    AccountingPermissionError,
)

from .models import CashTransaction
from .test_models import TreasuryFixtures

from .services.accounting import (
    _post_treasury_journal,
)

from .services.exceptions import (
    TreasuryAccountingError,
    TreasuryPermissionError,
    TreasuryValidationError,
)


User = get_user_model()


class RestrictedPostingTests(TreasuryFixtures):

    @classmethod
    def setUpTestData(cls):

        super().setUpTestData()

        cls.manager = User.objects.create_user(
            username="posting_manager",
            password="test-password",
            role="manager",
        )

        cls.cashier = User.objects.create_user(
            username="posting_cashier",
            password="test-password",
            role="cashier",
        )

        cls.accountant = User.objects.create_user(
            username="posting_accountant",
            password="test-password",
            role="accountant",
        )

    def post_journal(self, **overrides):

        data = {
            "user": self.owner,
            "description": "Restricted treasury posting",
            "entry_date": self.today,
            "source_reference": "RESTRICTED-POST-001",
            "lines": [
                {
                    "account_id": self.cash.pk,
                    "debit": "1000.00",
                },
                {
                    "account_id": self.capital.pk,
                    "credit": "1000.00",
                },
            ],
        }

        data.update(overrides)

        return _post_treasury_journal(**data)

    def complete_posting(self, user):

        with transaction.atomic():

            self.prepare_test_opening_counts()

            journal = self.post_journal(user=user)

            movement = self.make_transaction(
                journal_entry=journal,
                created_by=user,
            )

            movement.save()

        return journal

    def test_owner_can_post_treasury_journal(self):

        journal = self.complete_posting(self.owner)

        self.assertEqual(journal.status, "posted")

    def test_manager_can_post_treasury_journal(self):

        journal = self.complete_posting(self.manager)

        self.assertEqual(journal.status, "posted")

    def test_cashier_can_post_treasury_journal(self):

        journal = self.complete_posting(self.cashier)

        self.assertEqual(journal.status, "posted")

    def test_cashier_identity_preserved(self):

        journal = self.complete_posting(self.cashier)

        self.assertEqual(
            journal.created_by_id,
            self.cashier.pk,
        )

        self.assertEqual(
            journal.posted_by_id,
            self.cashier.pk,
        )

    def test_source_type_is_treasury(self):

        journal = self.complete_posting(self.owner)

        self.assertEqual(
            journal.source_type,
            "treasury",
        )

    def test_accountant_cannot_post_treasury_journal(self):

        with self.assertRaises(TreasuryPermissionError):

            self.post_journal(user=self.accountant)

    def test_anonymous_user_rejected(self):

        with self.assertRaises(TreasuryPermissionError):

            self.post_journal(user=AnonymousUser())

    def test_inactive_user_rejected(self):

        self.cashier.is_active = False

        self.cashier.save(
            update_fields=["is_active"],
        )

        with self.assertRaises(TreasuryPermissionError):

            self.post_journal(user=self.cashier)

    def test_stale_inactive_user_rejected(self):

        User.objects.filter(
            pk=self.cashier.pk,
        ).update(is_active=False)

        with self.assertRaises(TreasuryPermissionError):

            self.post_journal(user=self.cashier)

    def test_stale_user_role_rejected(self):

        User.objects.filter(
            pk=self.cashier.pk,
        ).update(role="accountant")

        with self.assertRaises(TreasuryPermissionError):

            self.post_journal(user=self.cashier)

    def test_cashier_cannot_post_manual_journal(self):

        with self.assertRaises(AccountingPermissionError):

            post_journal_entry(
                user=self.cashier,
                description="Unauthorized manual journal",
                entry_date=self.today,
                source_type="manual",
                source_reference="UNAUTHORIZED-MANUAL",
                lines=[
                    {
                        "account_id": self.cash.pk,
                        "debit": "1000.00",
                    },
                    {
                        "account_id": self.capital.pk,
                        "credit": "1000.00",
                    },
                ],
            )

    def test_cashier_cannot_use_public_treasury_posting(self):

        with self.assertRaises(AccountingPermissionError):

            post_journal_entry(
                user=self.cashier,
                description="Unauthorized public posting",
                entry_date=self.today,
                source_type="treasury",
                source_reference="UNAUTHORIZED-TREASURY",
                lines=[
                    {
                        "account_id": self.cash.pk,
                        "debit": "1000.00",
                    },
                    {
                        "account_id": self.capital.pk,
                        "credit": "1000.00",
                    },
                ],
            )

    def test_empty_source_reference_rejected(self):

        with self.assertRaises(TreasuryValidationError):

            self.post_journal(source_reference="")

    def test_long_source_reference_rejected(self):

        with self.assertRaises(TreasuryValidationError):

            self.post_journal(
                source_reference="A" * 101,
            )

    def test_empty_description_rejected(self):

        with self.assertRaises(TreasuryValidationError):

            self.post_journal(description=" ")

    def test_missing_entry_date_rejected(self):

        with self.assertRaises(TreasuryValidationError):

            self.post_journal(entry_date=None)

    def test_future_entry_date_rejected(self):

        with self.assertRaises(TreasuryValidationError):

            self.post_journal(
                entry_date=self.today + timedelta(days=1),
            )

    def test_invalid_entry_date_rejected(self):

        with self.assertRaises(TreasuryValidationError):

            self.post_journal(entry_date="invalid")

    def test_invalid_lines_type_rejected(self):

        with self.assertRaises(TreasuryValidationError):

            self.post_journal(lines="invalid")

    def test_single_line_rejected(self):

        with self.assertRaises(TreasuryValidationError):

            self.post_journal(
                lines=[
                    {
                        "account_id": self.cash.pk,
                        "debit": "1000.00",
                    },
                ],
            )

    def test_three_lines_rejected(self):

        with self.assertRaises(TreasuryValidationError):

            self.post_journal(
                lines=[
                    {
                        "account_id": self.cash.pk,
                        "debit": "1000.00",
                    },
                    {
                        "account_id": self.capital.pk,
                        "credit": "500.00",
                    },
                    {
                        "account_id": self.capital.pk,
                        "credit": "500.00",
                    },
                ],
            )

    def test_unbalanced_journal_rejected(self):

        with self.assertRaises(TreasuryAccountingError):

            self.post_journal(
                lines=[
                    {
                        "account_id": self.cash.pk,
                        "debit": "1000.00",
                    },
                    {
                        "account_id": self.capital.pk,
                        "credit": "900.00",
                    },
                ],
            )

    def test_missing_account_rejected(self):

        with self.assertRaises(TreasuryAccountingError):

            self.post_journal(
                lines=[
                    {
                        "account_id": 999999999,
                        "debit": "1000.00",
                    },
                    {
                        "account_id": self.capital.pk,
                        "credit": "1000.00",
                    },
                ],
            )

    def test_atomic_rollback_removes_journal(self):

        before = JournalEntry.objects.count()

        with self.assertRaises(RuntimeError):

            with transaction.atomic():

                self.post_journal(user=self.cashier)

                raise RuntimeError("Simulated failure")

        self.assertEqual(
            JournalEntry.objects.count(),
            before,
        )

    def test_atomic_rollback_removes_movement(self):

        before_journals = JournalEntry.objects.count()

        before_movements = CashTransaction.objects.count()

        with self.assertRaises(RuntimeError):

            with transaction.atomic():

                self.complete_posting(self.cashier)

                raise RuntimeError("Simulated failure")

        self.assertEqual(
            JournalEntry.objects.count(),
            before_journals,
        )

        self.assertEqual(
            CashTransaction.objects.count(),
            before_movements,
        )

    def test_rejected_request_creates_no_journal(self):

        before = JournalEntry.objects.count()

        with self.assertRaises(TreasuryPermissionError):

            self.post_journal(user=self.accountant)

        self.assertEqual(
            JournalEntry.objects.count(),
            before,
        )
