from decimal import Decimal
from uuid import uuid4
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.utils import timezone

from apps.accounting.models import JournalEntry

from .models import CashTransaction, CashSession
from .test_models import TreasuryFixtures

from .services.transactions import cash_in, cash_out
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
    InsufficientCashBalanceError,
)


User = get_user_model()


class CashOutServiceTests(TreasuryFixtures):

    @classmethod
    def setUpTestData(cls):

        super().setUpTestData()

        for role in ("manager", "cashier", "accountant"):

            user = User.objects.create_user(
                username=f"cash_out_{role}",
                password="test-password",
                role=role,
            )

            setattr(cls, role, user)

    def setUp(self):

        super().setUp()

        self.reference = uuid4()

        self.prepare_test_opening_counts()

        self.funding = cash_in(
            user=self.owner,
            session_id=self.session.pk,
            register_account_id=self.register_account.pk,
            counterpart_account_id=self.capital.pk,
            amount="1000.00",
            description="Initial cash funding",
            reference=uuid4(),
        )

    def pay(self, **overrides):

        data = {
            "user": self.owner,
            "session_id": self.session.pk,
            "register_account_id": self.register_account.pk,
            "counterpart_account_id": self.capital.pk,
            "amount": "300.00",
            "description": "Cash out service test",
            "reference": self.reference,
        }

        data.update(overrides)

        return cash_out(**data)

    def balance(self):

        result = get_register_account_balance(
            user=self.owner,
            register_account_id=self.register_account.pk,
        )

        return result["balance"]

    def test_owner_can_pay_cash(self):

        movement = self.pay()

        self.assertEqual(
            movement.amount,
            Decimal("300.00"),
        )

        self.assertEqual(
            movement.transaction_type,
            "cash_out",
        )

    def test_manager_can_pay_cash(self):

        movement = self.pay(user=self.manager)

        self.assertEqual(
            movement.created_by_id,
            self.manager.pk,
        )

    def test_cashier_rejected(self):

        with self.assertRaises(TreasuryPermissionError):

            self.pay(user=self.cashier)

    def test_accountant_rejected(self):

        with self.assertRaises(TreasuryPermissionError):

            self.pay(user=self.accountant)

    def test_anonymous_user_rejected(self):

        with self.assertRaises(TreasuryPermissionError):

            self.pay(user=AnonymousUser())

    def test_stale_inactive_user_rejected(self):

        User.objects.filter(
            pk=self.manager.pk,
        ).update(is_active=False)

        with self.assertRaises(TreasuryPermissionError):

            self.pay(user=self.manager)

    def test_stale_user_role_rejected(self):

        User.objects.filter(
            pk=self.manager.pk,
        ).update(role="accountant")

        with self.assertRaises(TreasuryPermissionError):

            self.pay(user=self.manager)

    def test_transaction_metadata(self):

        movement = self.pay()

        self.assertEqual(
            movement.reference,
            self.reference,
        )

        self.assertEqual(
            movement.source_account_id,
            self.register_account.pk,
        )

        self.assertEqual(
            movement.source_session_id,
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

        self.assertIsNone(movement.destination_account_id)
        self.assertIsNone(movement.destination_session_id)

    def test_journal_is_posted(self):

        journal = self.pay().journal_entry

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

        journal = self.pay().journal_entry

        lines = list(
            journal.lines.order_by("line_number")
        )

        self.assertEqual(len(lines), 2)

        self.assertEqual(
            lines[0].account_id,
            self.capital.pk,
        )

        self.assertEqual(
            lines[0].debit,
            Decimal("300.00"),
        )

        self.assertEqual(
            lines[0].credit,
            Decimal("0"),
        )

        self.assertEqual(
            lines[1].account_id,
            self.cash.pk,
        )

        self.assertEqual(
            lines[1].credit,
            Decimal("300.00"),
        )

        self.assertEqual(
            lines[1].debit,
            Decimal("0"),
        )

    def test_balance_decreases(self):

        self.pay()

        self.assertEqual(
            self.balance(),
            Decimal("700.00"),
        )

    def test_multiple_payments(self):

        self.pay()

        self.pay(
            reference=uuid4(),
            amount="200.00",
        )

        self.assertEqual(
            self.balance(),
            Decimal("500.00"),
        )

    def test_exact_available_balance_allowed(self):

        self.pay(amount="1000.00")

        self.assertEqual(
            self.balance(),
            Decimal("0"),
        )

    def test_insufficient_balance_rejected(self):

        with self.assertRaises(InsufficientCashBalanceError):

            self.pay(amount="1000.01")

        self.assertEqual(
            self.balance(),
            Decimal("1000.00"),
        )

    def test_payment_from_empty_balance_rejected(self):

        self.pay(amount="1000.00")

        with self.assertRaises(InsufficientCashBalanceError):

            self.pay(
                reference=uuid4(),
                amount="1.00",
            )

    def test_multiple_payments_cannot_overdraw(self):

        self.pay(amount="700.00")

        with self.assertRaises(InsufficientCashBalanceError):

            self.pay(
                reference=uuid4(),
                amount="400.00",
            )

        self.assertEqual(
            self.balance(),
            Decimal("300.00"),
        )

    def test_zero_amount_rejected(self):

        with self.assertRaises(InvalidCashAmountError):

            self.pay(amount="0")

    def test_negative_amount_rejected(self):

        with self.assertRaises(InvalidCashAmountError):

            self.pay(amount="-100")

    def test_float_amount_rejected(self):

        with self.assertRaises(InvalidCashAmountError):

            self.pay(amount=100.25)

    def test_excessive_precision_rejected(self):

        with self.assertRaises(InvalidCashAmountError):

            self.pay(amount="100.123")

    def test_non_finite_amount_rejected(self):

        for amount in ("NaN", "Infinity", "-Infinity"):

            with self.subTest(amount=amount):

                with self.assertRaises(InvalidCashAmountError):

                    self.pay(amount=amount)

    def test_invalid_reference_rejected(self):

        for reference in (None, "", "invalid", 123):

            with self.subTest(reference=reference):

                with self.assertRaises(InvalidCashTransactionError):

                    self.pay(reference=reference)

    def test_empty_description_rejected(self):

        with self.assertRaises(TreasuryValidationError):

            self.pay(description=" ")

    def test_missing_session_rejected(self):

        with self.assertRaises(CashSessionNotFoundError):

            self.pay(session_id=999999999)

    def test_missing_mapping_rejected(self):

        with self.assertRaises(RegisterAccountNotFoundError):

            self.pay(register_account_id=999999999)

    def test_missing_counterpart_rejected(self):

        with self.assertRaises(InvalidCashTransactionError):

            self.pay(counterpart_account_id=999999999)

    def test_managed_cash_counterpart_rejected(self):

        with self.assertRaises(InvalidCashTransactionError):

            self.pay(counterpart_account_id=self.cash.pk)

    def test_currency_mismatch_rejected(self):

        with self.assertRaises(InvalidCashTransactionError):

            self.pay(counterpart_account_id=self.usd_cash.pk)

    def test_closed_session_rejected(self):

        self.close_balanced_test_session()

        with self.assertRaises(SessionNotOpenError):

            self.pay()

    def test_identical_retry_returns_existing_transaction(self):

        first = self.pay()
        second = self.pay()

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

        self.pay()

        with self.assertRaises(DuplicateCashTransactionError):

            self.pay(amount="400.00")

    def test_retry_with_changed_description_rejected(self):

        self.pay()

        with self.assertRaises(DuplicateCashTransactionError):

            self.pay(description="Different description")

    def test_retry_with_changed_user_rejected(self):

        self.pay()

        with self.assertRaises(DuplicateCashTransactionError):

            self.pay(user=self.manager)

    def test_retry_with_changed_session_rejected(self):

        self.pay()

        with self.assertRaises(DuplicateCashTransactionError):

            self.pay(session_id=self.second_session.pk)

    def test_retry_with_changed_mapping_rejected(self):

        self.pay()

        with self.assertRaises(DuplicateCashTransactionError):

            self.pay(register_account_id=999999999)

    def test_retry_with_changed_counterpart_rejected(self):

        self.pay()

        with self.assertRaises(DuplicateCashTransactionError):

            self.pay(counterpart_account_id=self.cash.pk)

    def test_cash_in_reference_cannot_be_reused(self):

        with self.assertRaises(DuplicateCashTransactionError):

            self.pay(reference=self.funding.reference)

    def test_retry_after_session_closed(self):

        first = self.pay()

        self.close_balanced_test_session()

        second = self.pay()

        self.assertEqual(first.pk, second.pk)

    def test_retry_after_balance_depleted(self):

        first = self.pay(amount="1000.00")

        second = self.pay(amount="1000.00")

        self.assertEqual(first.pk, second.pk)

        self.assertEqual(
            self.balance(),
            Decimal("0"),
        )

    def test_retry_does_not_reduce_balance_twice(self):

        self.pay()
        self.pay()
        self.pay()

        self.assertEqual(
            self.balance(),
            Decimal("700.00"),
        )

    def test_insufficient_balance_creates_no_records(self):

        before_journals = JournalEntry.objects.count()
        before_movements = CashTransaction.objects.count()

        with self.assertRaises(InsufficientCashBalanceError):

            self.pay(amount="2000.00")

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

                self.pay()

        self.assertEqual(
            JournalEntry.objects.count(),
            before_journals,
        )

        self.assertEqual(
            CashTransaction.objects.count(),
            before_movements,
        )

        self.assertEqual(
            self.balance(),
            Decimal("1000.00"),
        )
