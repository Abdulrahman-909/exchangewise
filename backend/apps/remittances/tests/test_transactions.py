from decimal import Decimal
from io import StringIO
from uuid import uuid4
from unittest.mock import patch
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import IntegrityError, transaction, connections
from django.test import TransactionTestCase
from django.utils import timezone

from apps.accounting.models import Account, JournalEntry
from apps.accounting.services.balances import get_account_balance
from apps.accounting.services.posting import post_journal_entry
from apps.accounting.services.reversal import reverse_journal_entry

from apps.currencies.models import Currency

from apps.partners.services.management import create_partner
from apps.partners.services.accounts import create_partner_account

from apps.treasury.models import (
    CashRegister,
    CashRegisterAccount,
    CashSession,
    CashCount,
    CashTransaction,
)
from apps.treasury.services.transactions import cash_in, cash_out
from apps.treasury.services.exceptions import InsufficientCashBalanceError

from apps.remittances.models import (
    CommissionRule,
    Remittance,
    RemittancePayment,
    RemittanceEvent,
    RemittanceSequence,
)

from apps.remittances.services.transactions import (
    register_remittance,
    payout_remittance,
    confirm_outgoing_remittance,
    cancel_remittance,
)

from apps.remittances.services.exceptions import (
    RemittanceValidationError,
    RemittanceConflictError,
)


D = Decimal


class RemittanceIntegrationTests(TransactionTestCase):

    def setUp(self):

        self.owner = get_user_model().objects.create_user(
            username="remittance-owner",
            email="remittance-owner@example.test",
            password="test-password",
            role="owner",
        )

        self.currency = Currency.objects.create(
            code="AFN",
            name_en="Afghan Afghani",
            name_fa="AFN",
            decimal_places=2,
            is_active=True,
        )

        call_command(
            "seed_accounts",
            stdout=StringIO(),
        )

        self.partner = create_partner(
            user=self.owner,
            code="TEST01",
            name="Test Partner",
            province="Kabul",
        )

        self.partner_account = create_partner_account(
            user=self.owner,
            partner_id=self.partner.pk,
            currency_id=self.currency.pk,
        )

        self.cash_account = Account.objects.get(
            code="1100-AFN",
        )

        self.clearing = Account.objects.get(
            code="1500-AFN",
        )

        self.remittance_payable = Account.objects.get(
            code="2300-AFN",
        )

        self.commission_income = Account.objects.get(
            code="4100-AFN",
        )

        self.capital = Account.objects.get(
            code="3100-AFN",
        )

        self.register = CashRegister.objects.create(
            code="TEST-REGISTER",
            name_en="Test Register",
            name_fa="Test Register",
        )

        self.cash_mapping = CashRegisterAccount.objects.create(
            register=self.register,
            currency=self.currency,
            account=self.cash_account,
        )

        self.session = CashSession.objects.create(
            register=self.register,
            business_date=timezone.localdate(),
            status="open",
            opened_by=self.owner,
        )

        CashCount.objects.create(
            session=self.session,
            register_account=self.cash_mapping,
            count_type="opening",
            expected_amount=D("0"),
            counted_amount=D("0"),
            counted_by=self.owner,
        )

        cash_in(
            user=self.owner,
            reference=uuid4(),
            session_id=self.session.pk,
            register_account_id=self.cash_mapping.pk,
            counterpart_account_id=self.capital.pk,
            amount=D("100000"),
            description="Test capital funding",
        )

        for direction in ("incoming", "outgoing"):

            CommissionRule.objects.create(
                currency=self.currency,
                direction=direction,
                minimum_amount=D("0"),
                maximum_amount=None,
                commission_amount=D("1000"),
                created_by=self.owner,
            )

    def balance(self, account):

        return get_account_balance(
            account_id=account.pk,
        )

    def counts(self):

        return (
            Remittance.objects.count(),
            RemittancePayment.objects.count(),
            RemittanceEvent.objects.count(),
            RemittanceSequence.objects.count(),
            JournalEntry.objects.count(),
            CashTransaction.objects.count(),
        )

    def payload(self, direction="outgoing", **overrides):

        data = {
            "user": self.owner,
            "reference": uuid4(),
            "direction": direction,
            "partner_account_id": self.partner_account.pk,
            "sender_name": "Test Sender",
            "receiver_name": "Test Receiver",
            "amount": D("10000"),
            "commission_mode": "automatic",
            "commission_method": "added",
            "session_id": (
                self.session.pk
                if direction == "outgoing"
                else None
            ),
            "external_reference": (
                "REMOTE-001"
                if direction == "incoming"
                else ""
            ),
        }

        data.update(overrides)

        return data

    def create_remittance(self, direction="outgoing", **overrides):

        return register_remittance(
            **self.payload(direction, **overrides)
        )

    def test_outgoing_registration(self):

        result = self.create_remittance()

        self.assertEqual(result.status, "pending")
        self.assertEqual(result.number, 1)
        self.assertEqual(result.customer_amount, D("11000"))
        self.assertEqual(result.payout_amount, D("10000"))

        payment = result.payments.get(operation="registration")

        self.assertEqual(payment.amount, D("11000"))
        self.assertIsNotNone(payment.cash_transaction_id)
        self.assertIsNotNone(payment.allocation_journal_id)

        self.assertEqual(
            self.balance(self.cash_account),
            D("111000"),
        )

        self.assertEqual(
            self.balance(self.partner_account.payable_account),
            D("10500"),
        )

        self.assertEqual(
            self.balance(self.commission_income),
            D("500"),
        )

        self.assertEqual(
            self.balance(self.clearing),
            D("0"),
        )

    def test_incoming_registration(self):

        result = self.create_remittance(
            "incoming",
            commission_method="deducted",
        )

        self.assertEqual(result.payout_amount, D("9000"))

        payment = result.payments.get(operation="registration")

        self.assertEqual(payment.amount, D("9500"))
        self.assertIsNone(payment.cash_transaction_id)
        self.assertIsNone(payment.allocation_journal_id)

        self.assertEqual(
            self.balance(self.partner_account.receivable_account),
            D("9500"),
        )

        self.assertEqual(
            self.balance(self.remittance_payable),
            D("9000"),
        )

        self.assertEqual(
            self.balance(self.commission_income),
            D("500"),
        )

        self.assertEqual(
            self.balance(self.cash_account),
            D("100000"),
        )

    def test_incoming_payout(self):

        result = self.create_remittance(
            "incoming",
            commission_method="deducted",
        )

        result = payout_remittance(
            user=self.owner,
            reference=uuid4(),
            remittance_id=result.pk,
            session_id=self.session.pk,
        )

        self.assertEqual(result.status, "paid")

        self.assertEqual(
            self.balance(self.cash_account),
            D("91000"),
        )

        self.assertEqual(
            self.balance(self.remittance_payable),
            D("0"),
        )

        self.assertEqual(
            self.balance(self.partner_account.receivable_account),
            D("9500"),
        )

        self.assertEqual(result.payments.count(), 2)
        self.assertEqual(result.events.count(), 2)

    def test_outgoing_confirmation(self):

        result = self.create_remittance()

        journal_count = JournalEntry.objects.count()

        result = confirm_outgoing_remittance(
            user=self.owner,
            remittance_id=result.pk,
            confirmation="Partner confirmed payout",
        )

        self.assertEqual(result.status, "paid")
        self.assertEqual(result.payments.count(), 1)
        self.assertEqual(result.events.count(), 2)

        self.assertEqual(
            JournalEntry.objects.count(),
            journal_count,
        )

    def test_full_outgoing_refund(self):

        result = self.create_remittance()

        result = cancel_remittance(
            user=self.owner,
            reference=uuid4(),
            remittance_id=result.pk,
            session_id=self.session.pk,
            reason="Customer requested cancellation",
            partner_unpaid_confirmed=True,
        )

        self.assertEqual(result.status, "cancelled")

        refund = result.payments.get(operation="refund")

        self.assertEqual(refund.amount, D("11000"))

        self.assertEqual(
            self.balance(self.cash_account),
            D("100000"),
        )

        self.assertEqual(
            self.balance(self.partner_account.payable_account),
            D("0"),
        )

        self.assertEqual(
            self.balance(self.commission_income),
            D("0"),
        )

        self.assertEqual(
            self.balance(self.clearing),
            D("0"),
        )

        self.assertEqual(result.payments.count(), 2)
        self.assertEqual(result.events.count(), 2)

    def test_incoming_cancellation(self):

        result = self.create_remittance("incoming")

        result = cancel_remittance(
            user=self.owner,
            reference=uuid4(),
            remittance_id=result.pk,
            reason="Partner cancelled the instruction",
        )

        self.assertEqual(result.status, "cancelled")

        self.assertEqual(
            self.balance(self.partner_account.receivable_account),
            D("0"),
        )

        self.assertEqual(
            self.balance(self.remittance_payable),
            D("0"),
        )

        self.assertEqual(
            self.balance(self.commission_income),
            D("0"),
        )

        self.assertEqual(
            self.balance(self.cash_account),
            D("100000"),
        )

    def test_full_sender_commission_waiver(self):

        result = self.create_remittance(
            sender_discount=D("500"),
            commission_reason="Sender waived own commission",
        )

        self.assertEqual(result.sender_commission, D("0"))
        self.assertEqual(result.receiver_commission, D("500"))
        self.assertEqual(result.customer_amount, D("10500"))

        payment = result.payments.get(operation="registration")

        self.assertEqual(
            payment.allocation_journal.lines.count(),
            2,
        )

        self.assertEqual(
            self.balance(self.commission_income),
            D("0"),
        )

        self.assertEqual(
            self.balance(self.partner_account.payable_account),
            D("10500"),
        )

    def test_manual_zero_commission(self):

        result = self.create_remittance(
            commission_mode="manual",
            manual_commission=D("0"),
            commission_reason="Approved free remittance",
        )

        self.assertEqual(result.customer_amount, D("10000"))
        self.assertEqual(result.total_commission, D("0"))

        self.assertEqual(
            self.balance(self.partner_account.payable_account),
            D("10000"),
        )

    def test_registration_retry(self):

        payload = self.payload()

        first = register_remittance(**payload)

        before = self.counts()

        second = register_remittance(**payload)

        self.assertEqual(first.pk, second.pk)
        self.assertEqual(before, self.counts())

    def test_conflicting_registration_reference(self):

        payload = self.payload()

        register_remittance(**payload)

        before = self.counts()

        payload["amount"] = D("20000")

        with self.assertRaises(RemittanceConflictError):
            register_remittance(**payload)

        self.assertEqual(before, self.counts())

    def test_payout_retry(self):

        result = self.create_remittance("incoming")

        payload = {
            "user": self.owner,
            "reference": uuid4(),
            "remittance_id": result.pk,
            "session_id": self.session.pk,
        }

        payout_remittance(**payload)

        before = self.counts()

        payout_remittance(**payload)

        self.assertEqual(before, self.counts())

    def test_refund_retry(self):

        result = self.create_remittance()

        payload = {
            "user": self.owner,
            "reference": uuid4(),
            "remittance_id": result.pk,
            "session_id": self.session.pk,
            "reason": "Approved cancellation",
            "partner_unpaid_confirmed": True,
        }

        cancel_remittance(**payload)

        before = self.counts()

        cancel_remittance(**payload)

        self.assertEqual(before, self.counts())

    def test_duplicate_external_reference(self):

        self.create_remittance("incoming")

        before = self.counts()

        with self.assertRaises(RemittanceConflictError):
            self.create_remittance("incoming")

        self.assertEqual(before, self.counts())

    def test_cancel_paid_remittance_rejected(self):

        result = self.create_remittance("incoming")

        payout_remittance(
            user=self.owner,
            reference=uuid4(),
            remittance_id=result.pk,
            session_id=self.session.pk,
        )

        before = self.counts()

        with self.assertRaises(RemittanceConflictError):

            cancel_remittance(
                user=self.owner,
                reference=uuid4(),
                remittance_id=result.pk,
                reason="Invalid cancellation",
            )

        self.assertEqual(before, self.counts())

    def test_refund_requires_partner_confirmation(self):

        result = self.create_remittance()

        before = self.counts()

        with self.assertRaises(RemittanceValidationError):

            cancel_remittance(
                user=self.owner,
                reference=uuid4(),
                remittance_id=result.pk,
                session_id=self.session.pk,
                reason="Unconfirmed refund",
            )

        self.assertEqual(before, self.counts())

    def test_insufficient_cash_rolls_back(self):

        result = self.create_remittance(
            "incoming",
            amount=D("200000"),
        )

        before = self.counts()

        with self.assertRaises(InsufficientCashBalanceError):

            payout_remittance(
                user=self.owner,
                reference=uuid4(),
                remittance_id=result.pk,
                session_id=self.session.pk,
            )

        result.refresh_from_db()

        self.assertEqual(result.status, "pending")
        self.assertEqual(before, self.counts())

    def test_discount_reason_required(self):

        before = self.counts()

        with self.assertRaises(RemittanceValidationError):

            self.create_remittance(
                sender_discount=D("100"),
            )

        self.assertEqual(before, self.counts())

    def test_invalid_amount_precision(self):

        before = self.counts()

        with self.assertRaises(RemittanceValidationError):

            self.create_remittance(amount=D("100.001"))

        self.assertEqual(before, self.counts())

    def test_cashier_rejected(self):

        cashier = get_user_model().objects.create_user(
            username="remittance-cashier",
            email="remittance-cashier@example.test",
            password="test-password",
            role="cashier",
        )

        before = self.counts()

        with self.assertRaises(RemittanceValidationError):

            self.create_remittance(user=cashier)

        self.assertEqual(before, self.counts())

    def test_standalone_clearing_posting_rejected(self):

        before = self.counts()

        with self.assertRaises(IntegrityError):

            cash_in(
                user=self.owner,
                reference=uuid4(),
                session_id=self.session.pk,
                register_account_id=self.cash_mapping.pk,
                counterpart_account_id=self.clearing.pk,
                amount=D("1000"),
                description="Unauthorized clearing",
            )

        self.assertEqual(before, self.counts())

    def test_standalone_remittance_payable_rejected(self):

        before = self.counts()

        with self.assertRaises(IntegrityError):

            cash_in(
                user=self.owner,
                reference=uuid4(),
                session_id=self.session.pk,
                register_account_id=self.cash_mapping.pk,
                counterpart_account_id=self.remittance_payable.pk,
                amount=D("1000"),
                description="Unauthorized remittance payable",
            )

        self.assertEqual(before, self.counts())

    def test_standalone_partner_posting_rejected(self):

        before = self.counts()

        with self.assertRaises(IntegrityError):

            post_journal_entry(
                user=self.owner,
                source_type="remittance",
                source_reference=f"{uuid4()}:primary",
                description="Unauthorized partner posting",
                lines=[
                    {
                        "account_id":
                            self.partner_account.receivable_account_id,
                        "debit": D("1000"),
                    },
                    {
                        "account_id": self.capital.pk,
                        "credit": D("1000"),
                    },
                ],
            )

        self.assertEqual(before, self.counts())

    def test_status_change_without_payment_rejected(self):

        result = self.create_remittance("incoming")

        with self.assertRaises(IntegrityError):

            with transaction.atomic():

                Remittance.objects.filter(pk=result.pk).update(
                    status="paid",
                )

        result.refresh_from_db()

        self.assertEqual(result.status, "pending")

    def test_registration_without_event_rolls_back(self):

        before = self.counts()

        with patch(
            "apps.remittances.services.transactions._event",
            return_value=None,
        ):

            with self.assertRaises(IntegrityError):
                self.create_remittance()

        self.assertEqual(before, self.counts())

        self.assertEqual(
            self.balance(self.cash_account),
            D("100000"),
        )

    def test_wrong_payout_journal_rejected(self):

        result = self.create_remittance("incoming")

        before = self.counts()

        with self.assertRaises(IntegrityError):

            with transaction.atomic():

                movement = cash_out(
                    user=self.owner,
                    reference=uuid4(),
                    session_id=self.session.pk,
                    register_account_id=self.cash_mapping.pk,
                    counterpart_account_id=self.capital.pk,
                    amount=result.payout_amount,
                    description="Incorrect payout counterpart",
                )

                RemittancePayment.objects.create(
                    reference=uuid4(),
                    remittance=result,
                    operation="payout",
                    amount=result.payout_amount,
                    session=self.session,
                    cash_transaction=movement,
                    journal_entry=movement.journal_entry,
                    business_date=self.session.business_date,
                    created_by=self.owner,
                )

        self.assertEqual(before, self.counts())

    def test_direct_journal_reversal_rejected(self):

        result = self.create_remittance("incoming")

        payment = result.payments.get(operation="registration")

        before = self.counts()

        from apps.accounting.services.exceptions import InvalidReversalError

        with self.assertRaisesMessage(
            InvalidReversalError,
            "Module-generated journals must be reversed",
        ):

            reverse_journal_entry(
                user=self.owner,
                entry_id=payment.journal_entry_id,
                reason="Unauthorized reversal attempt",
            )

        self.assertEqual(before, self.counts())

    def test_concurrent_duplicate_registration(self):

        payload = self.payload()

        barrier = Barrier(2)

        def worker():

            try:
                data = dict(payload)

                data["user"] = get_user_model().objects.get(
                    pk=self.owner.pk,
                )

                barrier.wait(timeout=15)

                return register_remittance(**data).pk

            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as executor:

            first = executor.submit(worker)
            second = executor.submit(worker)

            first_id = first.result(timeout=60)
            second_id = second.result(timeout=60)

        self.assertEqual(first_id, second_id)

        self.assertEqual(Remittance.objects.count(), 1)
        self.assertEqual(RemittancePayment.objects.count(), 1)

        self.assertEqual(
            self.balance(self.cash_account),
            D("111000"),
        )
