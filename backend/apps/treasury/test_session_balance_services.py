from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.models import AnonymousUser
from django.db import transaction
from django.utils import timezone

from apps.accounting.models import JournalEntry

from .models import CashSession
from .test_models import TreasuryFixtures
from .migration_test_base import TreasuryMigrationTestCase

from .services.balances import get_session_balance

from .services.exceptions import (
    TreasuryPermissionError,
    TreasuryValidationError,
    CashSessionNotFoundError,
    RegisterAccountNotFoundError,
    InvalidRegisterAccountError,
)


class SessionBalanceServiceTests(TreasuryFixtures):

    def setUp(self):

        super().setUp()

        self.prepare_test_opening_counts()
        self.prepare_test_opening_counts(self.second_session)


    @classmethod
    def configure_test_registers(cls):

        super().configure_test_registers()

        from apps.accounting.models import Account
        from .models import CashRegisterAccount

        cls.second_cash = Account.objects.create(
            code="TEST-SESSION-BAL-AFN",
            name_en="Second Session Cash",
            name_fa="Second Session Cash",
            account_type="asset",
            currency=cls.afn,
            is_postable=True,
        )

        cls.second_mapping = CashRegisterAccount.objects.create(
            register=cls.second_register,
            currency=cls.afn,
            account=cls.second_cash,
        )

        cls.usd_mapping = CashRegisterAccount.objects.create(
            register=cls.register,
            currency=cls.usd,
            account=cls.usd_cash,
        )

    def get_balance(self, **overrides):

        data = {
            "user": self.owner,
            "session_id": self.session.pk,
            "register_account_id": self.register_account.pk,
        }

        data.update(overrides)

        return get_session_balance(**data)

    def create_cash_in(
        self,
        *,
        amount="1000.00",
        reference="SESSION-IN-001",
        session=None,
    ):

        if session is None:
            session = self.session

        with transaction.atomic():

            journal = self.make_journal(
                source_reference=reference,
                entry_date=session.business_date,
                lines=[
                    {
                        "account_id": self.cash.pk,
                        "debit": amount,
                    },
                    {
                        "account_id": self.capital.pk,
                        "credit": amount,
                    },
                ],
            )

            movement = self.make_transaction(
                destination_session=session,
                transaction_date=session.business_date,
                amount=Decimal(amount),
                journal_entry=journal,
            )

            movement.save()

        return movement

    def create_cash_out(self, amount="300.00"):

        with transaction.atomic():

            journal = self.make_journal(
                source_reference="SESSION-OUT-001",
                lines=[
                    {
                        "account_id": self.capital.pk,
                        "debit": amount,
                    },
                    {
                        "account_id": self.cash.pk,
                        "credit": amount,
                    },
                ],
            )

            movement = self.make_transaction(
                transaction_type="cash_out",
                source_account=self.register_account,
                source_session=self.session,
                destination_account=None,
                destination_session=None,
                amount=Decimal(amount),
                journal_entry=journal,
            )

            movement.save()

        return movement

    def create_transfer(
        self,
        *,
        incoming=False,
        amount="200.00",
    ):

        if incoming:

            source = self.second_mapping
            destination = self.register_account

            source_session = self.second_session
            destination_session = self.session

            reference = "SESSION-TRANSFER-IN"

        else:

            source = self.register_account
            destination = self.second_mapping

            source_session = self.session
            destination_session = self.second_session

            reference = "SESSION-TRANSFER-OUT"

        with transaction.atomic():

            journal = self.make_journal(
                source_reference=reference,
                lines=[
                    {
                        "account_id": destination.account_id,
                        "debit": amount,
                    },
                    {
                        "account_id": source.account_id,
                        "credit": amount,
                    },
                ],
            )

            movement = self.make_transaction(
                transaction_type="transfer",
                source_account=source,
                source_session=source_session,
                destination_account=destination,
                destination_session=destination_session,
                amount=Decimal(amount),
                journal_entry=journal,
            )

            movement.save()

        return movement

    def fund_second_register(self):

        with transaction.atomic():

            journal = self.make_journal(
                source_reference="SECOND-SESSION-FUNDING",
                lines=[
                    {
                        "account_id": self.second_cash.pk,
                        "debit": "1000.00",
                    },
                    {
                        "account_id": self.capital.pk,
                        "credit": "1000.00",
                    },
                ],
            )

            movement = self.make_transaction(
                destination_account=self.second_mapping,
                destination_session=self.second_session,
                amount=Decimal("1000.00"),
                journal_entry=journal,
            )

            movement.save()

        return movement

    def test_empty_session_has_zero_balance(self):

        result = self.get_balance()

        for field in (
            "opening_balance",
            "cash_in",
            "cash_out",
            "transfer_in",
            "transfer_out",
            "total_in",
            "total_out",
            "net_movement",
            "expected_balance",
        ):

            with self.subTest(field=field):

                self.assertEqual(
                    result[field],
                    Decimal("0"),
                )

    def test_balance_values_use_decimal(self):

        result = self.get_balance()

        self.assertIsInstance(
            result["expected_balance"],
            Decimal,
        )

    def test_cash_in_total(self):

        self.create_cash_in()

        result = self.get_balance()

        self.assertEqual(
            result["cash_in"],
            Decimal("1000.00"),
        )

        self.assertEqual(
            result["expected_balance"],
            Decimal("1000.00"),
        )

    def test_multiple_cash_in_transactions(self):

        self.create_cash_in()

        self.create_cash_in(
            amount="500.00",
            reference="SESSION-IN-002",
        )

        self.assertEqual(
            self.get_balance()["cash_in"],
            Decimal("1500.00"),
        )

    def test_cash_out_total(self):

        self.create_cash_in()
        self.create_cash_out()

        result = self.get_balance()

        self.assertEqual(
            result["cash_out"],
            Decimal("300.00"),
        )

        self.assertEqual(
            result["expected_balance"],
            Decimal("700.00"),
        )

    def test_transfer_out_total(self):

        self.create_cash_in()
        self.create_transfer()

        result = self.get_balance()

        self.assertEqual(
            result["transfer_out"],
            Decimal("200.00"),
        )

        self.assertEqual(
            result["expected_balance"],
            Decimal("800.00"),
        )

    def test_transfer_in_total(self):

        self.fund_second_register()
        self.create_transfer(incoming=True)

        result = self.get_balance()

        self.assertEqual(
            result["transfer_in"],
            Decimal("200.00"),
        )

        self.assertEqual(
            result["expected_balance"],
            Decimal("200.00"),
        )

    def test_transfer_visible_on_both_sessions(self):

        self.create_cash_in()
        self.create_transfer()

        source = self.get_balance()

        destination = self.get_balance(
            session_id=self.second_session.pk,
            register_account_id=self.second_mapping.pk,
        )

        self.assertEqual(
            source["transfer_out"],
            Decimal("200.00"),
        )

        self.assertEqual(
            destination["transfer_in"],
            Decimal("200.00"),
        )

    def test_complete_session_calculation(self):

        self.create_cash_in()
        self.fund_second_register()
        self.create_cash_out()

        self.create_transfer(
            incoming=True,
            amount="200.00",
        )

        self.create_transfer(
            amount="100.00",
        )

        result = self.get_balance()

        expected = {
            "cash_in": "1000.00",
            "cash_out": "300.00",
            "transfer_in": "200.00",
            "transfer_out": "100.00",
            "total_in": "1200.00",
            "total_out": "400.00",
            "net_movement": "800.00",
            "expected_balance": "800.00",
        }

        for field, value in expected.items():

            with self.subTest(field=field):

                self.assertEqual(
                    result[field],
                    Decimal(value),
                )

    def test_currency_isolation(self):

        self.create_cash_in()

        result = self.get_balance(
            register_account_id=self.usd_mapping.pk,
        )

        self.assertEqual(result["currency"], "USD")

        self.assertEqual(
            result["expected_balance"],
            Decimal("0"),
        )

    def test_session_isolation(self):

        self.fund_second_register()

        result = self.get_balance()

        self.assertEqual(
            result["cash_in"],
            Decimal("0"),
        )

    def test_session_metadata(self):

        result = self.get_balance()

        self.assertEqual(
            result["session_id"],
            self.session.pk,
        )

        self.assertEqual(
            result["register_id"],
            self.register.pk,
        )

        self.assertEqual(
            result["business_date"],
            self.today,
        )

        self.assertEqual(
            result["session_status"],
            "open",
        )

    def test_closed_session_balance_visible(self):

        self.create_cash_in()

        self.close_balanced_test_session()

        result = self.get_balance()

        self.assertEqual(
            result["session_status"],
            "closed",
        )

        self.assertEqual(
            result["expected_balance"],
            Decimal("1000.00"),
        )

    def test_missing_session_rejected(self):

        with self.assertRaises(CashSessionNotFoundError):

            self.get_balance(session_id=999999999)

    def test_missing_mapping_rejected(self):

        with self.assertRaises(RegisterAccountNotFoundError):

            self.get_balance(
                register_account_id=999999999,
            )

    def test_mapping_from_other_register_rejected(self):

        with self.assertRaises(InvalidRegisterAccountError):

            self.get_balance(
                register_account_id=self.second_mapping.pk,
            )

    def test_invalid_session_id_rejected(self):

        for value in (0, -1, True, "1", None):

            with self.subTest(value=value):

                with self.assertRaises(TreasuryValidationError):

                    self.get_balance(session_id=value)

    def test_invalid_mapping_id_rejected(self):

        for value in (0, -1, True, "1", None):

            with self.subTest(value=value):

                with self.assertRaises(TreasuryValidationError):

                    self.get_balance(
                        register_account_id=value,
                    )

    def test_anonymous_user_rejected(self):

        with self.assertRaises(TreasuryPermissionError):

            self.get_balance(user=AnonymousUser())

    def test_balance_read_creates_no_journal(self):

        before = JournalEntry.objects.count()

        self.get_balance()

        self.assertEqual(
            JournalEntry.objects.count(),
            before,
        )


class HistoricalSessionBalanceTests(TreasuryMigrationTestCase):

    def setUp(self):

        super().setUp()

        TreasuryFixtures.setUpTestData.__func__(self)

    prepare_test_opening_counts = (
        TreasuryFixtures.prepare_test_opening_counts
    )

    prepare_balanced_session_counts = (
        TreasuryFixtures.prepare_balanced_session_counts
    )

    close_balanced_test_session = (
        TreasuryFixtures.close_balanced_test_session
    )

    get_balance = SessionBalanceServiceTests.get_balance


    def test_previous_day_opening_balance(self):

        from unittest.mock import patch
        from uuid import uuid4

        from apps.accounting.models import Account
        from .models import CashRegister, CashRegisterAccount
        from .services.transactions import cash_in

        register = CashRegister.objects.create(
            code="HISTORY",
            name_en="Historical Register",
            name_fa="Historical Register",
        )

        account = Account.objects.create(
            code="TEST-HISTORY-AFN",
            name_en="Historical Cash AFN",
            name_fa="Historical Cash AFN",
            account_type="asset",
            currency=self.afn,
            is_postable=True,
        )

        mapping = CashRegisterAccount.objects.create(
            register=register,
            currency=self.afn,
            account=account,
        )

        previous_time = timezone.now() - timedelta(days=1)
        previous_date = timezone.localdate(previous_time)

        with self.historical_fixture_state():

            with patch(
                "django.utils.timezone.now",
                return_value=previous_time,
            ):

                previous_session = CashSession.objects.create(
                    register=register,
                    business_date=previous_date,
                    opened_by=self.owner,
                    status="open",
                )

                self.prepare_test_opening_counts(previous_session)

                cash_in(
                    user=self.owner,
                    session_id=previous_session.pk,
                    register_account_id=mapping.pk,
                    counterpart_account_id=self.capital.pk,
                    amount="500.00",
                    description="Previous day funding",
                    reference=uuid4(),
                )

                self.close_balanced_test_session(previous_session)

        previous_session.refresh_from_db()

        self.assertEqual(previous_session.status, "closed")

        current_session = CashSession.objects.create(
            register=register,
            business_date=self.today,
            opened_by=self.owner,
            status="open",
        )

        result = self.get_balance(
            session_id=current_session.pk,
            register_account_id=mapping.pk,
        )

        self.assertEqual(
            result["opening_balance"],
            Decimal("500.00"),
        )

        self.assertEqual(
            result["cash_in"],
            Decimal("0"),
        )

        self.assertEqual(
            result["expected_balance"],
            Decimal("500.00"),
        )
