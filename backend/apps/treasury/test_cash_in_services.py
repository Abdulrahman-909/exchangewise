from decimal import Decimal
from uuid import uuid4
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.utils import timezone

from apps.accounting.models import JournalEntry

from .models import CashTransaction, CashSession
from .test_models import TreasuryFixtures

from .services.transactions import cash_in
from .services.balances import get_register_account_balance

from .services.exceptions import (
    TreasuryPermissionError,
    TreasuryValidationError,
    InvalidCashTransactionError,
    InvalidCashAmountError,
    CashSessionNotFoundError,
    RegisterAccountNotFoundError,
    SessionNotOpenError,
    DuplicateCashTransactionError,
)


User = get_user_model()


class CashInServiceTests(TreasuryFixtures):

    @classmethod
    def setUpTestData(cls):

        super().setUpTestData()

        for role in ("manager", "cashier", "accountant"):

            user = User.objects.create_user(
                username=f"cash_in_{role}",
                password="test-password",
                role=role,
            )

            setattr(cls, role, user)

    def setUp(self):

        super().setUp()

        self.reference = uuid4()

        self.prepare_test_opening_counts()

    def receive(self, **overrides):

        data = {
            "user": self.owner,
            "session_id": self.session.pk,
            "register_account_id": self.register_account.pk,
            "counterpart_account_id": self.capital.pk,
            "amount": "1000.00",
            "description": "Cash in service test",
            "reference": self.reference,
        }

        data.update(overrides)

        return cash_in(**data)

    def test_owner_can_receive_cash(self):

        movement = self.receive()

        self.assertEqual(
            movement.amount,
            Decimal("1000.00"),
        )

        self.assertEqual(
            movement.transaction_type,
            "cash_in",
        )

    def test_manager_can_receive_cash(self):

        movement = self.receive(user=self.manager)

        self.assertEqual(
            movement.created_by_id,
            self.manager.pk,
        )

    def test_cashier_rejected_pending_policy(self):

        with self.assertRaises(TreasuryPermissionError):

            self.receive(user=self.cashier)

    def test_accountant_rejected(self):

        with self.assertRaises(TreasuryPermissionError):

            self.receive(user=self.accountant)

    def test_anonymous_user_rejected(self):

        with self.assertRaises(TreasuryPermissionError):

            self.receive(user=AnonymousUser())

    def test_stale_inactive_user_rejected(self):

        User.objects.filter(
            pk=self.manager.pk,
        ).update(is_active=False)

        with self.assertRaises(TreasuryPermissionError):

            self.receive(user=self.manager)

    def test_stale_user_role_rejected(self):

        User.objects.filter(
            pk=self.manager.pk,
        ).update(role="accountant")

        with self.assertRaises(TreasuryPermissionError):

            self.receive(user=self.manager)

    def test_transaction_metadata(self):

        movement = self.receive()

        self.assertEqual(
            movement.reference,
            self.reference,
        )

        self.assertEqual(
            movement.destination_account_id,
            self.register_account.pk,
        )

        self.assertEqual(
            movement.destination_session_id,
            self.session.pk,
        )

        self.assertEqual(
            movement.currency_id,
            self.afn.pk,
        )

        self.assertEqual(
            movement.transaction_date,
            self.today,
        )

        self.assertIsNone(movement.source_account_id)
        self.assertIsNone(movement.source_session_id)

    def test_journal_is_posted(self):

        journal = self.receive().journal_entry

        self.assertEqual(journal.status, "posted")
        self.assertEqual(journal.source_type, "treasury")

        self.assertEqual(
            journal.source_reference,
            str(self.reference),
        )

        self.assertEqual(
            journal.created_by_id,
            self.owner.pk,
        )

    def test_journal_has_correct_lines(self):

        journal = self.receive().journal_entry

        lines = list(
            journal.lines.order_by("line_number")
        )

        self.assertEqual(len(lines), 2)

        self.assertEqual(
            lines[0].account_id,
            self.cash.pk,
        )

        self.assertEqual(
            lines[0].debit,
            Decimal("1000.00"),
        )

        self.assertEqual(
            lines[0].credit,
            Decimal("0"),
        )

        self.assertEqual(
            lines[1].account_id,
            self.capital.pk,
        )

        self.assertEqual(
            lines[1].credit,
            Decimal("1000.00"),
        )

        self.assertEqual(
            lines[1].debit,
            Decimal("0"),
        )

    def test_register_balance_increases(self):

        self.receive()

        result = get_register_account_balance(
            user=self.owner,
            register_account_id=self.register_account.pk,
        )

        self.assertEqual(
            result["balance"],
            Decimal("1000.00"),
        )

    def test_multiple_cash_receipts(self):

        self.receive()

        self.receive(
            reference=uuid4(),
            amount="500.00",
        )

        result = get_register_account_balance(
            user=self.owner,
            register_account_id=self.register_account.pk,
        )

        self.assertEqual(
            result["balance"],
            Decimal("1500.00"),
        )

    def test_zero_amount_rejected(self):

        with self.assertRaises(InvalidCashAmountError):

            self.receive(amount="0")

    def test_negative_amount_rejected(self):

        with self.assertRaises(InvalidCashAmountError):

            self.receive(amount="-100")

    def test_float_amount_rejected(self):

        with self.assertRaises(InvalidCashAmountError):

            self.receive(amount=100.25)

    def test_excessive_precision_rejected(self):

        with self.assertRaises(InvalidCashAmountError):

            self.receive(amount="100.123")

    def test_non_finite_amount_rejected(self):

        for amount in ("NaN", "Infinity", "-Infinity"):

            with self.subTest(amount=amount):

                with self.assertRaises(InvalidCashAmountError):

                    self.receive(amount=amount)

    def test_invalid_reference_rejected(self):

        for reference in (None, "", "invalid", 123):

            with self.subTest(reference=reference):

                with self.assertRaises(InvalidCashTransactionError):

                    self.receive(reference=reference)

    def test_empty_description_rejected(self):

        with self.assertRaises(TreasuryValidationError):

            self.receive(description=" ")

    def test_missing_session_rejected(self):

        with self.assertRaises(CashSessionNotFoundError):

            self.receive(session_id=999999999)

    def test_missing_mapping_rejected(self):

        with self.assertRaises(RegisterAccountNotFoundError):

            self.receive(
                register_account_id=999999999,
            )

    def test_missing_counterpart_rejected(self):

        with self.assertRaises(InvalidCashTransactionError):

            self.receive(
                counterpart_account_id=999999999,
            )

    def test_managed_cash_counterpart_rejected(self):

        with self.assertRaises(InvalidCashTransactionError):

            self.receive(
                counterpart_account_id=self.cash.pk,
            )

    def test_currency_mismatch_rejected(self):

        with self.assertRaises(InvalidCashTransactionError):

            self.receive(
                counterpart_account_id=self.usd_cash.pk,
            )

    def test_closed_session_rejected(self):

        self.close_balanced_test_session()

        with self.assertRaises(SessionNotOpenError):

            self.receive()

    def test_identical_retry_returns_existing_transaction(self):

        first = self.receive()
        second = self.receive()

        self.assertEqual(first.pk, second.pk)

        self.assertEqual(
            CashTransaction.objects.filter(
                reference=self.reference,
            ).count(),
            1,
        )

        self.assertEqual(
            JournalEntry.objects.filter(
                source_type="treasury",
                source_reference=str(self.reference),
            ).count(),
            1,
        )

    def test_retry_with_changed_amount_rejected(self):

        self.receive()

        with self.assertRaises(DuplicateCashTransactionError):

            self.receive(amount="2000.00")

    def test_retry_with_changed_description_rejected(self):

        self.receive()

        with self.assertRaises(DuplicateCashTransactionError):

            self.receive(description="Different description")

    def test_retry_with_changed_user_rejected(self):

        self.receive()

        with self.assertRaises(DuplicateCashTransactionError):

            self.receive(user=self.manager)

    def test_retry_with_changed_session_rejected(self):

        self.receive()

        with self.assertRaises(DuplicateCashTransactionError):

            self.receive(
                session_id=self.second_session.pk,
            )

    def test_retry_with_changed_counterpart_rejected(self):

        self.receive()

        with self.assertRaises(DuplicateCashTransactionError):

            self.receive(
                counterpart_account_id=self.cash.pk,
            )

    def test_retry_after_session_closed(self):

        first = self.receive()

        self.close_balanced_test_session()

        second = self.receive()

        self.assertEqual(first.pk, second.pk)

    def test_retry_does_not_increase_balance(self):

        self.receive()
        self.receive()
        self.receive()

        result = get_register_account_balance(
            user=self.owner,
            register_account_id=self.register_account.pk,
        )

        self.assertEqual(
            result["balance"],
            Decimal("1000.00"),
        )

    def test_rejected_request_creates_no_records(self):

        before_journals = JournalEntry.objects.count()
        before_movements = CashTransaction.objects.count()

        with self.assertRaises(InvalidCashAmountError):

            self.receive(amount="-500")

        self.assertEqual(
            JournalEntry.objects.count(),
            before_journals,
        )

        self.assertEqual(
            CashTransaction.objects.count(),
            before_movements,
        )

    def test_movement_failure_rolls_back_journal(self):

        before_journals = JournalEntry.objects.count()
        before_movements = CashTransaction.objects.count()

        with patch(
            "apps.treasury.services.transactions."
            "CashTransaction.objects.create",
            side_effect=RuntimeError("Simulated failure"),
        ):

            with self.assertRaises(RuntimeError):

                self.receive()

        self.assertEqual(
            JournalEntry.objects.count(),
            before_journals,
        )

        self.assertEqual(
            CashTransaction.objects.count(),
            before_movements,
        )

        result = get_register_account_balance(
            user=self.owner,
            register_account_id=self.register_account.pk,
        )

        self.assertEqual(
            result["balance"],
            Decimal("0"),
        )
