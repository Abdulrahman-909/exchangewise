from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch

from django.db import IntegrityError, transaction
from django.utils import timezone

from .models import (
    CashRegister,
    CashRegisterAccount,
    CashSession,
    CashCount,
)
from .test_models import TreasuryFixtures
from .migration_test_base import TreasuryMigrationTestCase


class BusinessDateDatabaseTests(TreasuryMigrationTestCase):

    def setUp(self):

        super().setUp()

        TreasuryFixtures.setUpTestData.__func__(self)

        self.previous_time = timezone.now() - timedelta(days=1)
        self.previous_date = timezone.localdate(
            self.previous_time
        )

        self.history_register = CashRegister.objects.create(
            code="DB-HISTORY",
            name_en="Historical Database Register",
            name_fa="Historical Database Register",
        )

        self.history_mapping = CashRegisterAccount.objects.create(
            register=self.history_register,
            currency=self.usd,
            account=self.usd_cash,
        )

    def create_historical_session(self):

        with self.historical_fixture_state():

            with patch(
                "django.utils.timezone.now",
                return_value=self.previous_time,
            ):

                session = CashSession.objects.create(
                    register=self.history_register,
                    business_date=self.previous_date,
                    opened_by=self.owner,
                )

        return session

    def test_database_rejects_historical_session_creation(self):

        with self.assertRaisesMessage(
            IntegrityError,
            "Cash sessions can only be opened "
            "for the current business date.",
        ):

            with transaction.atomic():

                CashSession.objects.create(
                    register=self.history_register,
                    business_date=self.previous_date,
                    opened_by=self.owner,
                )

        self.assertFalse(
            CashSession.objects.filter(
                register=self.history_register,
            ).exists()
        )

    def test_database_rejects_historical_session_closure(self):

        session = self.create_historical_session()

        with self.assertRaisesMessage(
            IntegrityError,
            "Historical cash sessions require "
            "the management recovery workflow.",
        ):

            with transaction.atomic():

                CashSession.objects.filter(
                    pk=session.pk,
                ).update(
                    status="closed",
                    closed_by=self.owner,
                    closed_at=timezone.now(),
                )

        session.refresh_from_db()

        self.assertEqual(session.status, "open")
        self.assertIsNone(session.closed_at)
        self.assertIsNone(session.closed_by_id)

    def assert_historical_count_rejected(self, count_type):

        session = self.create_historical_session()

        with self.assertRaisesMessage(
            IntegrityError,
            "Cash counts require the current business date.",
        ):

            with transaction.atomic():

                CashCount.objects.create(
                    session=session,
                    register_account=self.history_mapping,
                    count_type=count_type,
                    expected_amount=Decimal("0.00"),
                    counted_amount=Decimal("0.00"),
                    counted_by=self.owner,
                )

        self.assertFalse(
            CashCount.objects.filter(
                session=session,
            ).exists()
        )

    def test_database_rejects_historical_opening_count(self):

        self.assert_historical_count_rejected("opening")

    def test_database_rejects_historical_closing_count(self):

        self.assert_historical_count_rejected("closing")

    def test_current_date_session_creation_allowed(self):

        session = CashSession.objects.create(
            register=self.history_register,
            business_date=self.today,
            opened_by=self.owner,
        )

        self.assertEqual(session.business_date, self.today)
        self.assertEqual(session.status, "open")

    def test_historical_session_noop_update_allowed(self):

        session = self.create_historical_session()

        updated = CashSession.objects.filter(
            pk=session.pk,
        ).update(
            status="open",
        )

        self.assertEqual(updated, 1)

        session.refresh_from_db()

        self.assertEqual(session.status, "open")
        self.assertEqual(
            session.business_date,
            self.previous_date,
        )

    def prepare_historical_transaction_sessions(self):

        from apps.accounting.models import Account

        second_register = CashRegister.objects.create(
            code="DB-HISTORY-SECOND",
            name_en="Second Historical Register",
            name_fa="Second Historical Register",
        )

        second_account = Account.objects.create(
            code="TEST-HISTORY-SECOND-USD",
            name_en="Historical USD Cash",
            name_fa="Historical USD Cash",
            account_type="asset",
            currency=self.usd,
            is_postable=True,
        )

        self.second_history_mapping = (
            CashRegisterAccount.objects.create(
                register=second_register,
                currency=self.usd,
                account=second_account,
            )
        )

        self.usd_capital = Account.objects.create(
            code="TEST-HISTORY-CAPITAL-USD",
            name_en="Historical USD Capital",
            name_fa="Historical USD Capital",
            account_type="equity",
            currency=self.usd,
            is_postable=True,
        )

        with self.historical_fixture_state():

            with patch(
                "django.utils.timezone.now",
                return_value=self.previous_time,
            ):

                self.history_session = CashSession.objects.create(
                    register=self.history_register,
                    business_date=self.previous_date,
                    opened_by=self.owner,
                )

                self.second_history_session = (
                    CashSession.objects.create(
                        register=second_register,
                        business_date=self.previous_date,
                        opened_by=self.owner,
                    )
                )

                for session, mapping in (
                    (
                        self.history_session,
                        self.history_mapping,
                    ),
                    (
                        self.second_history_session,
                        self.second_history_mapping,
                    ),
                ):

                    CashCount.objects.create(
                        session=session,
                        register_account=mapping,
                        count_type="opening",
                        expected_amount=Decimal("0.00"),
                        counted_amount=Decimal("0.00"),
                        counted_by=self.owner,
                    )

    def assert_historical_transaction_rejected(
        self,
        *,
        transaction_type,
        debit_account,
        credit_account,
        **sides,
    ):

        from uuid import uuid4

        from apps.accounting.models import (
            JournalEntry,
            JournalEntryLine,
        )

        from .models import CashTransaction

        reference = uuid4()

        journal_before = JournalEntry.objects.count()
        lines_before = JournalEntryLine.objects.count()
        movements_before = CashTransaction.objects.count()

        with self.assertRaisesMessage(
            IntegrityError,
            "Cash transactions require the current business date.",
        ):

            with transaction.atomic():

                journal = TreasuryFixtures.make_journal(
                    self,
                    source_reference=str(reference),
                    entry_date=self.previous_date,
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
                    currency=self.usd,
                    amount=Decimal("100.00"),
                    transaction_date=self.previous_date,
                    description="Historical transaction test",
                    journal_entry=journal,
                    created_by=self.owner,
                    **sides,
                )

        self.assertEqual(
            JournalEntry.objects.count(),
            journal_before,
        )

        self.assertEqual(
            JournalEntryLine.objects.count(),
            lines_before,
        )

        self.assertEqual(
            CashTransaction.objects.count(),
            movements_before,
        )

    def test_database_rejects_historical_cash_in(self):

        self.prepare_historical_transaction_sessions()

        self.assert_historical_transaction_rejected(
            transaction_type="cash_in",
            debit_account=self.history_mapping.account,
            credit_account=self.usd_capital,
            destination_account=self.history_mapping,
            destination_session=self.history_session,
        )

    def test_database_rejects_historical_cash_out(self):

        self.prepare_historical_transaction_sessions()

        self.assert_historical_transaction_rejected(
            transaction_type="cash_out",
            debit_account=self.usd_capital,
            credit_account=self.history_mapping.account,
            source_account=self.history_mapping,
            source_session=self.history_session,
        )

    def test_database_rejects_historical_cash_transfer(self):

        self.prepare_historical_transaction_sessions()

        self.assert_historical_transaction_rejected(
            transaction_type="transfer",
            debit_account=self.second_history_mapping.account,
            credit_account=self.history_mapping.account,
            source_account=self.history_mapping,
            source_session=self.history_session,
            destination_account=self.second_history_mapping,
            destination_session=self.second_history_session,
        )

    def test_historical_closing_count_with_opening_rejected(self):

        self.prepare_historical_transaction_sessions()

        with self.assertRaisesMessage(
            IntegrityError,
            "Cash counts require the current business date.",
        ):

            with transaction.atomic():

                CashCount.objects.create(
                    session=self.history_session,
                    register_account=self.history_mapping,
                    count_type="closing",
                    expected_amount=Decimal("0.00"),
                    counted_amount=Decimal("0.00"),
                    counted_by=self.owner,
                )

        self.assertFalse(
            CashCount.objects.filter(
                session=self.history_session,
                count_type="closing",
            ).exists()
        )
