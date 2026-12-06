from decimal import Decimal
from uuid import uuid4
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.utils import timezone

from apps.accounting.models import Account, JournalEntry

from .models import (
    CashTransaction,
    CashSession,
    CashRegisterAccount,
)

from .test_models import TreasuryFixtures

from .services.transactions import (
    cash_in,
    cash_out,
    cash_transfer,
)

from .services.balances import (
    get_register_account_balance,
)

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


class CashTransferServiceTests(TreasuryFixtures):

    @classmethod
    def configure_test_registers(cls):

        super().configure_test_registers()

        for role in ("manager", "cashier", "accountant"):

            user = User.objects.create_user(
                username=f"cash_transfer_{role}",
                password="test-password",
                role=role,
            )

            setattr(cls, role, user)

        cls.second_cash = Account.objects.create(
            code="TEST-TRANSFER-AFN",
            name_en="Second Transfer Cash",
            name_fa="Second Transfer Cash",
            account_type="asset",
            currency=cls.afn,
            is_postable=True,
        )

        cls.second_mapping = CashRegisterAccount.objects.create(
            register_id=cls.second_register.pk,
            currency=cls.afn,
            account=cls.second_cash,
        )

        cls.usd_mapping = CashRegisterAccount.objects.create(
            register_id=cls.second_register.pk,
            currency=cls.usd,
            account=cls.usd_cash,
        )

    def setUp(self):

        super().setUp()

        self.reference = uuid4()

        self.prepare_test_opening_counts()
        self.prepare_test_opening_counts(self.second_session)

        self.funding = cash_in(
            user=self.owner,
            session_id=self.session.pk,
            register_account_id=self.register_account.pk,
            counterpart_account_id=self.capital.pk,
            amount="1000.00",
            description="Initial transfer funding",
            reference=uuid4(),
        )

    def transfer(self, **overrides):

        data = {
            "user": self.owner,
            "source_session_id": self.session.pk,
            "destination_session_id": self.second_session.pk,
            "source_register_account_id": self.register_account.pk,
            "destination_register_account_id": self.second_mapping.pk,
            "amount": "300.00",
            "description": "Cash transfer service test",
            "reference": self.reference,
        }

        data.update(overrides)

        return cash_transfer(**data)

    def balance(self, mapping):

        result = get_register_account_balance(
            user=self.owner,
            register_account_id=mapping.pk,
        )

        return result["balance"]

    def test_owner_can_transfer_cash(self):

        movement = self.transfer()

        self.assertEqual(
            movement.amount,
            Decimal("300.00"),
        )

        self.assertEqual(
            movement.transaction_type,
            "transfer",
        )

    def test_manager_can_transfer_cash(self):

        movement = self.transfer(user=self.manager)

        self.assertEqual(
            movement.created_by_id,
            self.manager.pk,
        )

    def test_cashier_rejected(self):

        with self.assertRaises(TreasuryPermissionError):

            self.transfer(user=self.cashier)

    def test_accountant_rejected(self):

        with self.assertRaises(TreasuryPermissionError):

            self.transfer(user=self.accountant)

    def test_anonymous_user_rejected(self):

        with self.assertRaises(TreasuryPermissionError):

            self.transfer(user=AnonymousUser())

    def test_stale_inactive_user_rejected(self):

        User.objects.filter(
            pk=self.manager.pk,
        ).update(is_active=False)

        with self.assertRaises(TreasuryPermissionError):

            self.transfer(user=self.manager)

    def test_stale_user_role_rejected(self):

        User.objects.filter(
            pk=self.manager.pk,
        ).update(role="cashier")

        with self.assertRaises(TreasuryPermissionError):

            self.transfer(user=self.manager)

    def test_transaction_metadata(self):

        movement = self.transfer()

        self.assertEqual(
            movement.reference,
            self.reference,
        )

        self.assertEqual(
            movement.source_account_id,
            self.register_account.pk,
        )

        self.assertEqual(
            movement.destination_account_id,
            self.second_mapping.pk,
        )

        self.assertEqual(
            movement.source_session_id,
            self.session.pk,
        )

        self.assertEqual(
            movement.destination_session_id,
            self.second_session.pk,
        )

        self.assertEqual(
            movement.currency_id,
            self.afn.pk,
        )

        self.assertEqual(
            movement.transaction_date,
            self.today,
        )

    def test_journal_is_posted(self):

        journal = self.transfer().journal_entry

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

        journal = self.transfer().journal_entry

        lines = list(
            journal.lines.order_by("line_number")
        )

        self.assertEqual(len(lines), 2)

        self.assertEqual(
            lines[0].account_id,
            self.second_cash.pk,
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

    def test_source_balance_decreases(self):

        self.transfer()

        self.assertEqual(
            self.balance(self.register_account),
            Decimal("700.00"),
        )

    def test_destination_balance_increases(self):

        self.transfer()

        self.assertEqual(
            self.balance(self.second_mapping),
            Decimal("300.00"),
        )

    def test_total_cash_remains_unchanged(self):

        self.transfer()

        total = (
            self.balance(self.register_account)
            + self.balance(self.second_mapping)
        )

        self.assertEqual(
            total,
            Decimal("1000.00"),
        )

    def test_multiple_transfers(self):

        self.transfer()

        self.transfer(
            reference=uuid4(),
            amount="200.00",
        )

        self.assertEqual(
            self.balance(self.register_account),
            Decimal("500.00"),
        )

        self.assertEqual(
            self.balance(self.second_mapping),
            Decimal("500.00"),
        )

    def test_reverse_direction_transfer(self):

        self.transfer()

        self.transfer(
            reference=uuid4(),
            source_session_id=self.second_session.pk,
            destination_session_id=self.session.pk,
            source_register_account_id=self.second_mapping.pk,
            destination_register_account_id=self.register_account.pk,
            amount="100.00",
        )

        self.assertEqual(
            self.balance(self.register_account),
            Decimal("800.00"),
        )

        self.assertEqual(
            self.balance(self.second_mapping),
            Decimal("200.00"),
        )

    def test_exact_available_balance_allowed(self):

        self.transfer(amount="1000.00")

        self.assertEqual(
            self.balance(self.register_account),
            Decimal("0"),
        )

        self.assertEqual(
            self.balance(self.second_mapping),
            Decimal("1000.00"),
        )

    def test_insufficient_balance_rejected(self):

        with self.assertRaises(InsufficientCashBalanceError):

            self.transfer(amount="1000.01")

    def test_empty_source_balance_rejected(self):

        self.transfer(amount="1000.00")

        with self.assertRaises(InsufficientCashBalanceError):

            self.transfer(
                reference=uuid4(),
                amount="1.00",
            )

    def test_multiple_transfers_cannot_overdraw(self):

        self.transfer(amount="700.00")

        with self.assertRaises(InsufficientCashBalanceError):

            self.transfer(
                reference=uuid4(),
                amount="400.00",
            )

        self.assertEqual(
            self.balance(self.register_account),
            Decimal("300.00"),
        )

    def test_same_account_rejected(self):

        with self.assertRaises(InvalidCashTransactionError):

            self.transfer(
                destination_register_account_id=self.register_account.pk,
            )

    def test_same_session_rejected(self):

        with self.assertRaises(InvalidCashTransactionError):

            self.transfer(
                destination_session_id=self.session.pk,
            )

    def test_currency_mismatch_rejected(self):

        with self.assertRaises(InvalidCashTransactionError):

            self.transfer(
                destination_register_account_id=self.usd_mapping.pk,
            )

    def test_wrong_session_register_rejected(self):

        with self.assertRaises(TreasuryValidationError):

            self.transfer(
                source_session_id=self.second_session.pk,
                destination_session_id=self.session.pk,
            )

    def test_closed_source_session_rejected(self):

        self.close_balanced_test_session()

        with self.assertRaises(SessionNotOpenError):

            self.transfer()

    def test_closed_destination_session_rejected(self):

        self.close_balanced_test_session(self.second_session)

        with self.assertRaises(SessionNotOpenError):

            self.transfer()

    def test_missing_source_session_rejected(self):

        with self.assertRaises(CashSessionNotFoundError):

            self.transfer(source_session_id=999999999)

    def test_missing_destination_session_rejected(self):

        with self.assertRaises(CashSessionNotFoundError):

            self.transfer(destination_session_id=999999999)

    def test_missing_source_mapping_rejected(self):

        with self.assertRaises(RegisterAccountNotFoundError):

            self.transfer(
                source_register_account_id=999999999,
            )

    def test_missing_destination_mapping_rejected(self):

        with self.assertRaises(RegisterAccountNotFoundError):

            self.transfer(
                destination_register_account_id=999999999,
            )

    def test_zero_amount_rejected(self):

        with self.assertRaises(InvalidCashAmountError):

            self.transfer(amount="0")

    def test_negative_amount_rejected(self):

        with self.assertRaises(InvalidCashAmountError):

            self.transfer(amount="-100")

    def test_float_amount_rejected(self):

        with self.assertRaises(InvalidCashAmountError):

            self.transfer(amount=100.25)

    def test_excessive_precision_rejected(self):

        with self.assertRaises(InvalidCashAmountError):

            self.transfer(amount="100.123")

    def test_non_finite_amount_rejected(self):

        for amount in ("NaN", "Infinity", "-Infinity"):

            with self.subTest(amount=amount):

                with self.assertRaises(InvalidCashAmountError):

                    self.transfer(amount=amount)

    def test_invalid_reference_rejected(self):

        for reference in (None, "", "invalid", 123):

            with self.subTest(reference=reference):

                with self.assertRaises(InvalidCashTransactionError):

                    self.transfer(reference=reference)

    def test_empty_description_rejected(self):

        with self.assertRaises(TreasuryValidationError):

            self.transfer(description=" ")

    def test_identical_retry_returns_existing_transaction(self):

        first = self.transfer()
        second = self.transfer()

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

        self.transfer()

        with self.assertRaises(DuplicateCashTransactionError):

            self.transfer(amount="400.00")

    def test_retry_with_changed_description_rejected(self):

        self.transfer()

        with self.assertRaises(DuplicateCashTransactionError):

            self.transfer(description="Different description")

    def test_retry_with_changed_user_rejected(self):

        self.transfer()

        with self.assertRaises(DuplicateCashTransactionError):

            self.transfer(user=self.manager)

    def test_retry_with_changed_source_session_rejected(self):

        self.transfer()

        with self.assertRaises(DuplicateCashTransactionError):

            self.transfer(source_session_id=999999999)

    def test_retry_with_changed_destination_session_rejected(self):

        self.transfer()

        with self.assertRaises(DuplicateCashTransactionError):

            self.transfer(destination_session_id=999999999)

    def test_retry_with_changed_source_mapping_rejected(self):

        self.transfer()

        with self.assertRaises(DuplicateCashTransactionError):

            self.transfer(
                source_register_account_id=999999999,
            )

    def test_retry_with_changed_destination_mapping_rejected(self):

        self.transfer()

        with self.assertRaises(DuplicateCashTransactionError):

            self.transfer(
                destination_register_account_id=999999999,
            )

    def test_cash_in_reference_cannot_be_reused(self):

        with self.assertRaises(DuplicateCashTransactionError):

            self.transfer(reference=self.funding.reference)

    def test_cash_out_reference_cannot_be_reused(self):

        payment = cash_out(
            user=self.owner,
            session_id=self.session.pk,
            register_account_id=self.register_account.pk,
            counterpart_account_id=self.capital.pk,
            amount="100.00",
            description="Cash out reference test",
            reference=uuid4(),
        )

        with self.assertRaises(DuplicateCashTransactionError):

            self.transfer(reference=payment.reference)

    def test_retry_after_sessions_closed(self):

        first = self.transfer()

        self.close_balanced_test_session()
        self.close_balanced_test_session(self.second_session)

        second = self.transfer()

        self.assertEqual(first.pk, second.pk)

    def test_retry_after_source_balance_depleted(self):

        first = self.transfer(amount="1000.00")
        second = self.transfer(amount="1000.00")

        self.assertEqual(first.pk, second.pk)

        self.assertEqual(
            self.balance(self.register_account),
            Decimal("0"),
        )

    def test_retry_does_not_change_balances_twice(self):

        self.transfer()
        self.transfer()
        self.transfer()

        self.assertEqual(
            self.balance(self.register_account),
            Decimal("700.00"),
        )

        self.assertEqual(
            self.balance(self.second_mapping),
            Decimal("300.00"),
        )

    def test_insufficient_balance_creates_no_records(self):

        before_journals = JournalEntry.objects.count()
        before_movements = CashTransaction.objects.count()

        with self.assertRaises(InsufficientCashBalanceError):

            self.transfer(amount="2000.00")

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

                self.transfer()

        self.assertEqual(
            JournalEntry.objects.count(),
            before_journals,
        )

        self.assertEqual(
            CashTransaction.objects.count(),
            before_movements,
        )

        self.assertEqual(
            self.balance(self.register_account),
            Decimal("1000.00"),
        )

        self.assertEqual(
            self.balance(self.second_mapping),
            Decimal("0"),
        )
