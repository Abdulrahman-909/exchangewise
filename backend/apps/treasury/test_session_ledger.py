from django.db import IntegrityError, transaction
from django.utils import timezone

from .models import CashSession
from .test_models import TreasuryFixtures


class SessionLedgerProtectionTests(TreasuryFixtures):

    def close_directly(self):

        return CashSession.objects.filter(
            pk=self.session.pk,
        ).update(
            status="closed",
            closed_by=self.owner,
            closed_at=timezone.now(),
        )

    def assert_closure_rejected(self, message):

        with self.assertRaisesMessage(
            IntegrityError,
            message,
        ):

            with transaction.atomic():

                self.close_directly()

        self.session.refresh_from_db()

        self.assertEqual(self.session.status, "open")
        self.assertIsNone(self.session.closed_at)

    def create_counts(
        self,
        *,
        opening_expected=0,
        closing_expected=0,
    ):

        self.make_count(
            count_type="opening",
            expected_amount=opening_expected,
            counted_amount=opening_expected,
        ).save(force_insert=True)

        self.make_count(
            count_type="closing",
            expected_amount=closing_expected,
            counted_amount=closing_expected,
        ).save(force_insert=True)

    def test_incorrect_opening_balance_rejected(self):

        self.create_counts(
            opening_expected=100,
            closing_expected=0,
        )

        self.assert_closure_rejected(
            "Opening count does not match the accounting ledger."
        )

    def test_incorrect_closing_balance_rejected(self):

        self.create_counts(
            opening_expected=0,
            closing_expected=100,
        )

        self.assert_closure_rejected(
            "Closing count does not match the accounting ledger."
        )

    def test_correct_zero_balances_allowed(self):

        self.create_counts()

        self.assertEqual(self.close_directly(), 1)

        self.session.refresh_from_db()

        self.assertEqual(self.session.status, "closed")

    def test_correct_balance_with_cash_movement_allowed(self):

        self.prepare_test_opening_counts()

        movement = self.make_transaction()

        movement.save(force_insert=True)

        self.prepare_balanced_session_counts()

        self.assertEqual(self.close_directly(), 1)

        self.session.refresh_from_db()

        self.assertEqual(self.session.status, "closed")

    def test_incorrect_closing_balance_after_movement_rejected(self):

        self.prepare_test_opening_counts()

        movement = self.make_transaction()

        movement.save(force_insert=True)

        self.make_count(
            count_type="closing",
            expected_amount=0,
            counted_amount=0,
        ).save(force_insert=True)

        self.assert_closure_rejected(
            "Closing count does not match the accounting ledger."
        )
