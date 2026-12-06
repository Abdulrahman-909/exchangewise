from uuid import uuid4

from apps.accounting.models import Account, JournalEntry

from .models import CashRegisterAccount, CashTransaction
from .test_models import TreasuryFixtures

from .services.counts import record_opening_count

from .services.transactions import (
    cash_in,
    cash_out,
    cash_transfer,
)

from .services.exceptions import InvalidCashTransactionError


class OpeningCountProtectionTests(TreasuryFixtures):

    ERROR_MESSAGE = (
        "An opening count is required before "
        "recording cash transactions."
    )

    @classmethod
    def configure_test_registers(cls):

        super().configure_test_registers()

        cls.second_cash = Account.objects.create(
            code="TEST-OPEN-SECOND-AFN",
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

        cls.usd_capital = Account.objects.create(
            code="TEST-OPEN-USD-EQUITY",
            name_en="USD Equity",
            name_fa="USD Equity",
            account_type="equity",
            currency=cls.usd,
            is_postable=True,
        )

    # -----------------------------------------
    # Helpers
    # -----------------------------------------

    def opening(self, **overrides):

        data = {
            "user": self.owner,
            "session_id": self.session.pk,
            "register_account_id": self.register_account.pk,
            "counted_amount": "0.00",
        }

        data.update(overrides)

        return record_opening_count(**data)

    def open_second(self):

        return self.opening(
            session_id=self.second_session.pk,
            register_account_id=self.second_mapping.pk,
        )

    def receive(self, **overrides):

        data = {
            "user": self.owner,
            "session_id": self.session.pk,
            "register_account_id": self.register_account.pk,
            "counterpart_account_id": self.capital.pk,
            "amount": "1000.00",
            "description": "Opening protection funding",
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
            "description": "Opening protection payment",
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
            "description": "Opening protection transfer",
            "reference": uuid4(),
        }

        data.update(overrides)

        return cash_transfer(**data)

    def assert_opening_required(self, operation):

        with self.assertRaisesMessage(
            InvalidCashTransactionError,
            self.ERROR_MESSAGE,
        ):

            operation()

    def assert_no_records_created(self, operation):

        journals_before = JournalEntry.objects.count()
        movements_before = CashTransaction.objects.count()

        self.assert_opening_required(operation)

        self.assertEqual(
            JournalEntry.objects.count(),
            journals_before,
        )

        self.assertEqual(
            CashTransaction.objects.count(),
            movements_before,
        )

    # -----------------------------------------
    # Missing opening count protection
    # -----------------------------------------

    def test_cash_in_without_opening_rejected(self):

        self.assert_opening_required(self.receive)

    def test_cash_out_without_opening_rejected(self):

        self.assert_opening_required(self.pay)

    def test_transfer_without_source_opening_rejected(self):

        self.open_second()

        self.assert_opening_required(self.transfer)

    def test_transfer_without_destination_opening_rejected(self):

        self.opening()
        self.receive()

        self.assert_opening_required(self.transfer)

    def test_transfer_without_both_openings_rejected(self):

        self.assert_opening_required(self.transfer)

    # -----------------------------------------
    # Valid operations
    # -----------------------------------------

    def test_cash_in_after_opening_allowed(self):

        self.opening()

        movement = self.receive()

        self.assertIsNotNone(movement.pk)

    def test_cash_out_after_opening_allowed(self):

        self.opening()
        self.receive()

        movement = self.pay()

        self.assertIsNotNone(movement.pk)

    def test_transfer_after_both_openings_allowed(self):

        self.opening()
        self.open_second()
        self.receive()

        movement = self.transfer()

        self.assertIsNotNone(movement.pk)

    # -----------------------------------------
    # Opening count isolation
    # -----------------------------------------

    def test_opening_count_isolated_by_currency(self):

        self.opening()

        self.assert_opening_required(
            lambda: self.receive(
                register_account_id=self.usd_mapping.pk,
                counterpart_account_id=self.usd_capital.pk,
            )
        )

    def test_opening_count_isolated_by_register(self):

        self.opening()

        self.assert_opening_required(
            lambda: self.receive(
                session_id=self.second_session.pk,
                register_account_id=self.second_mapping.pk,
            )
        )

    # -----------------------------------------
    # Accounting integrity
    # -----------------------------------------

    def test_rejected_cash_in_creates_no_records(self):

        self.assert_no_records_created(self.receive)

    def test_rejected_cash_out_creates_no_records(self):

        self.assert_no_records_created(self.pay)

    def test_rejected_transfer_creates_no_records(self):

        self.opening()
        self.receive()

        self.assert_no_records_created(self.transfer)

    # -----------------------------------------
    # Database opening count protection
    # -----------------------------------------

    def assert_database_opening_required(
        self,
        *,
        transaction_type,
        debit_account,
        credit_account,
        **sides,
    ):

        from django.db import IntegrityError, transaction

        journals_before = JournalEntry.objects.count()
        movements_before = CashTransaction.objects.count()

        reference = uuid4()

        with self.assertRaisesMessage(
            IntegrityError,
            self.ERROR_MESSAGE,
        ):

            with transaction.atomic():

                journal = self.make_journal(
                    source_reference=str(reference),
                    lines=[
                        {
                            "account_id": debit_account.pk,
                            "debit": "100.00",
                        },
                        {
                            "account_id": credit_account.pk,
                            "credit": "100.00",
                        },
                    ],
                )

                CashTransaction.objects.create(
                    reference=reference,
                    transaction_type=transaction_type,
                    currency=self.afn,
                    amount="100.00",
                    transaction_date=self.today,
                    description="Database opening protection",
                    journal_entry=journal,
                    created_by=self.owner,
                    **sides,
                )

        self.assertEqual(
            JournalEntry.objects.count(),
            journals_before,
        )

        self.assertEqual(
            CashTransaction.objects.count(),
            movements_before,
        )

        self.assertFalse(
            JournalEntry.objects.filter(
                source_reference=str(reference),
            ).exists()
        )

        self.assertFalse(
            CashTransaction.objects.filter(
                reference=reference,
            ).exists()
        )

    def test_database_cash_out_without_opening_rejected(self):

        self.assert_database_opening_required(
            transaction_type="cash_out",
            debit_account=self.capital,
            credit_account=self.cash,
            source_account=self.register_account,
            source_session=self.session,
        )

    def test_database_transfer_without_source_opening_rejected(self):

        self.open_second()

        self.assert_database_opening_required(
            transaction_type="transfer",
            debit_account=self.second_cash,
            credit_account=self.cash,
            source_account=self.register_account,
            source_session=self.session,
            destination_account=self.second_mapping,
            destination_session=self.second_session,
        )

    def test_database_transfer_without_destination_opening_rejected(self):

        self.opening()
        self.receive()

        self.assert_database_opening_required(
            transaction_type="transfer",
            debit_account=self.second_cash,
            credit_account=self.cash,
            source_account=self.register_account,
            source_session=self.session,
            destination_account=self.second_mapping,
            destination_session=self.second_session,
        )

    def test_database_transfer_without_both_openings_rejected(self):

        self.assert_database_opening_required(
            transaction_type="transfer",
            debit_account=self.second_cash,
            credit_account=self.cash,
            source_account=self.register_account,
            source_session=self.session,
            destination_account=self.second_mapping,
            destination_session=self.second_session,
        )
