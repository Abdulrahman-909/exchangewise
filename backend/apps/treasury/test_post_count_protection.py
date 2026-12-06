from uuid import uuid4

from django.db import IntegrityError, transaction

from apps.accounting.models import Account, JournalEntry

from .models import CashRegisterAccount, CashTransaction
from .test_models import TreasuryFixtures

from .services.counts import (
    record_opening_count,
    record_closing_count,
)

from .services.transactions import (
    cash_in,
    cash_out,
    cash_transfer,
)

from .services.exceptions import (
    InvalidCashTransactionError,
)


class PostCountProtectionTests(TreasuryFixtures):

    @classmethod
    def configure_test_registers(cls):

        super().configure_test_registers()

        cls.second_cash = Account.objects.create(
            code="TEST-COUNT-SECOND-AFN",
            name_en="Second Cash AFN",
            name_fa="Second Cash AFN",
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
            register_id=cls.register.pk,
            currency=cls.usd,
            account=cls.usd_cash,
        )

    def setUp(self):

        self.reference = uuid4()

        record_opening_count(
            user=self.owner,
            session_id=self.session.pk,
            register_account_id=self.register_account.pk,
            counted_amount="0",
        )

        record_opening_count(
            user=self.owner,
            session_id=self.second_session.pk,
            register_account_id=self.second_mapping.pk,
            counted_amount="0",
        )

        self.funding = self.receive(
            reference=self.reference,
        )

    def receive(self, **overrides):

        data = {
            "user": self.owner,
            "session_id": self.session.pk,
            "register_account_id": self.register_account.pk,
            "counterpart_account_id": self.capital.pk,
            "amount": "1000.00",
            "description": "Post count funding",
            "reference": uuid4(),
        }

        data.update(overrides)

        return cash_in(**data)

    def pay(self, **overrides):

        data = {
            "user": self.owner,
            "session_id": self.session.pk,
            "register_account_id": self.register_account.pk,
            "counterpart_account_id": self.capital.pk,
            "amount": "100.00",
            "description": "Post count payment",
            "reference": uuid4(),
        }

        data.update(overrides)

        return cash_out(**data)

    def transfer(self, **overrides):

        data = {
            "user": self.owner,
            "source_session_id": self.session.pk,
            "destination_session_id": self.second_session.pk,
            "source_register_account_id": self.register_account.pk,
            "destination_register_account_id": self.second_mapping.pk,
            "amount": "100.00",
            "description": "Post count transfer",
            "reference": uuid4(),
        }

        data.update(overrides)

        return cash_transfer(**data)

    def close_count(self, **overrides):

        data = {
            "user": self.owner,
            "session_id": self.session.pk,
            "register_account_id": self.register_account.pk,
            "counted_amount": "1000.00",
        }

        data.update(overrides)

        return record_closing_count(**data)

    # -----------------------------------------
    # Service protection
    # -----------------------------------------

    def test_cash_in_blocked_after_closing_count(self):

        self.close_count()

        with self.assertRaises(InvalidCashTransactionError):

            self.receive()

    def test_cash_out_blocked_after_closing_count(self):

        self.close_count()

        with self.assertRaises(InvalidCashTransactionError):

            self.pay()

    def test_transfer_blocked_when_source_counted(self):

        self.close_count()

        with self.assertRaises(InvalidCashTransactionError):

            self.transfer()

    def test_transfer_blocked_when_destination_counted(self):

        self.close_count(
            session_id=self.second_session.pk,
            register_account_id=self.second_mapping.pk,
            counted_amount="0",
        )

        with self.assertRaises(InvalidCashTransactionError):

            self.transfer()

    def test_cash_in_allowed_before_closing_count(self):

        movement = self.receive()

        self.assertIsNotNone(movement.pk)

    def test_cash_out_allowed_before_closing_count(self):

        movement = self.pay()

        self.assertIsNotNone(movement.pk)

    def test_transfer_allowed_before_closing_count(self):

        movement = self.transfer()

        self.assertIsNotNone(movement.pk)

    def test_other_register_remains_operational(self):

        self.close_count()

        movement = self.receive(
            session_id=self.second_session.pk,
            register_account_id=self.second_mapping.pk,
        )

        self.assertIsNotNone(movement.pk)

    def test_other_currency_remains_operational(self):

        usd_capital = Account.objects.create(
            code="TEST-COUNT-USD-EQUITY",
            name_en="USD Equity",
            name_fa="USD Equity",
            account_type="equity",
            currency=self.usd,
            is_postable=True,
        )

        from .services.counts import record_opening_count

        record_opening_count(
            user=self.owner,
            session_id=self.session.pk,
            register_account_id=self.usd_mapping.pk,
            counted_amount="0.00",
            notes="USD opening count",
        )

        self.close_count()

        movement = self.receive(
            register_account_id=self.usd_mapping.pk,
            counterpart_account_id=usd_capital.pk,
        )

        self.assertIsNotNone(movement.pk)

    # -----------------------------------------
    # Idempotency protection
    # -----------------------------------------

    def test_cash_in_retry_allowed_after_count(self):

        self.close_count()

        movement = self.receive(
            reference=self.reference,
        )

        self.assertEqual(
            movement.pk,
            self.funding.pk,
        )

    def test_cash_out_retry_allowed_after_count(self):

        reference = uuid4()

        original = self.pay(
            reference=reference,
        )

        self.close_count(
            counted_amount="900",
        )

        repeated = self.pay(
            reference=reference,
        )

        self.assertEqual(
            original.pk,
            repeated.pk,
        )

    def test_transfer_retry_allowed_after_count(self):

        reference = uuid4()

        original = self.transfer(
            reference=reference,
        )

        self.close_count(
            counted_amount="900",
        )

        self.close_count(
            session_id=self.second_session.pk,
            register_account_id=self.second_mapping.pk,
            counted_amount="100",
        )

        repeated = self.transfer(
            reference=reference,
        )

        self.assertEqual(
            original.pk,
            repeated.pk,
        )

    # -----------------------------------------
    # Accounting integrity
    # -----------------------------------------

    def test_blocked_cash_in_creates_no_records(self):

        self.close_count()

        journals = JournalEntry.objects.count()
        movements = CashTransaction.objects.count()

        with self.assertRaises(InvalidCashTransactionError):

            self.receive()

        self.assertEqual(
            JournalEntry.objects.count(),
            journals,
        )

        self.assertEqual(
            CashTransaction.objects.count(),
            movements,
        )

    def test_blocked_cash_out_creates_no_records(self):

        self.close_count()

        journals = JournalEntry.objects.count()
        movements = CashTransaction.objects.count()

        with self.assertRaises(InvalidCashTransactionError):

            self.pay()

        self.assertEqual(
            JournalEntry.objects.count(),
            journals,
        )

        self.assertEqual(
            CashTransaction.objects.count(),
            movements,
        )

    def test_blocked_transfer_creates_no_records(self):

        self.close_count()

        journals = JournalEntry.objects.count()
        movements = CashTransaction.objects.count()

        with self.assertRaises(InvalidCashTransactionError):

            self.transfer()

        self.assertEqual(
            JournalEntry.objects.count(),
            journals,
        )

        self.assertEqual(
            CashTransaction.objects.count(),
            movements,
        )

    # -----------------------------------------
    # Database trigger protection
    # -----------------------------------------

    def test_database_rejects_direct_cash_in_after_count(self):

        self.close_count()

        with self.assertRaisesMessage(
            IntegrityError,
            "Cash transactions are not allowed after a closing count.",
        ):

            with transaction.atomic():

                journal = self.make_journal(
                    source_reference=str(uuid4()),
                )

                movement = self.make_transaction(
                    reference=uuid4(),
                    journal_entry=journal,
                )

                movement.save(force_insert=True)

    def test_database_rejects_direct_cash_out_after_count(self):

        self.close_count()

        with self.assertRaisesMessage(
            IntegrityError,
            "Cash transactions are not allowed after a closing count.",
        ):

            with transaction.atomic():

                journal = self.make_journal(
                    source_reference=str(uuid4()),
                    lines=[
                        {
                            "account_id": self.capital.pk,
                            "debit": "100.00",
                        },
                        {
                            "account_id": self.cash.pk,
                            "credit": "100.00",
                        },
                    ],
                )

                CashTransaction.objects.create(
                    reference=uuid4(),
                    transaction_type="cash_out",
                    source_account=self.register_account,
                    source_session=self.session,
                    currency=self.afn,
                    amount="100.00",
                    transaction_date=self.session.business_date,
                    description="Direct cash out",
                    journal_entry=journal,
                    created_by=self.owner,
                )

    def test_database_rejects_direct_transfer_after_count(self):

        self.close_count(
            session_id=self.second_session.pk,
            register_account_id=self.second_mapping.pk,
            counted_amount="0",
        )

        with self.assertRaisesMessage(
            IntegrityError,
            "Cash transactions are not allowed after a closing count.",
        ):

            with transaction.atomic():

                journal = self.make_journal(
                    source_reference=str(uuid4()),
                    lines=[
                        {
                            "account_id": self.second_cash.pk,
                            "debit": "100.00",
                        },
                        {
                            "account_id": self.cash.pk,
                            "credit": "100.00",
                        },
                    ],
                )

                CashTransaction.objects.create(
                    reference=uuid4(),
                    transaction_type="transfer",
                    source_account=self.register_account,
                    destination_account=self.second_mapping,
                    source_session=self.session,
                    destination_session=self.second_session,
                    currency=self.afn,
                    amount="100.00",
                    transaction_date=self.session.business_date,
                    description="Direct cash transfer",
                    journal_entry=journal,
                    created_by=self.owner,
                )
