from datetime import timedelta

from django.contrib.auth import get_user_model

from .models import CashSession, CashCount, CashTransaction
from .test_models import TreasuryFixtures
from .migration_test_base import TreasuryMigrationTestCase

from .services.sessions import (
    close_cash_session,
    get_cash_session,
    list_cash_sessions,
)

from .services.exceptions import InvalidCashSessionError


User = get_user_model()


class BusinessDateProtectionTests(TreasuryMigrationTestCase):

    def setUp(self):

        super().setUp()

        TreasuryFixtures.setUpTestData.__func__(self)

        self.manager = User.objects.create_user(
            username="business_date_manager",
            password="test-password",
            role="manager",
        )

        self.cashier = User.objects.create_user(
            username="business_date_cashier",
            password="test-password",
            role="cashier",
        )

    def create_historical_session(self):

        from unittest.mock import patch

        from apps.accounting.models import Account
        from .models import CashRegister, CashRegisterAccount

        register = CashRegister.objects.create(
            code="HISTORICAL-DATE",
            name_en="Historical Date Register",
            name_fa="Historical Date Register",
        )

        account = Account.objects.create(
            code="TEST-HISTORICAL-DATE-AFN",
            name_en="Historical Date Cash",
            name_fa="Historical Date Cash",
            account_type="asset",
            currency=self.afn,
            is_postable=True,
        )

        CashRegisterAccount.objects.create(
            register=register,
            currency=self.afn,
            account=account,
        )

        from django.utils import timezone

        previous_time = timezone.now() - timedelta(days=1)
        previous_date = timezone.localdate(previous_time)

        with patch(
            "django.utils.timezone.now",
            return_value=previous_time,
        ):

            session = CashSession.objects.create(
                register=register,
                business_date=previous_date,
                opened_by=self.owner,
                status="open",
            )

        return session

    def prepare_historical_session(self):

        with self.historical_fixture_state():

            session = self.create_historical_session()

        return session

    def assert_historical_closing_rejected(self, user):

        session = self.prepare_historical_session()

        with self.assertRaisesMessage(
            InvalidCashSessionError,
            "Historical cash sessions require "
            "the management recovery workflow.",
        ):

            close_cash_session(
                user=user,
                session_id=session.pk,
            )

        session.refresh_from_db()

        self.assertEqual(session.status, "open")
        self.assertIsNone(session.closed_at)
        self.assertIsNone(session.closed_by_id)

    def test_owner_cannot_close_historical_session_normally(self):

        self.assert_historical_closing_rejected(
            self.owner,
        )

    def test_manager_cannot_close_historical_session_normally(self):

        self.assert_historical_closing_rejected(
            self.manager,
        )

    def test_cashier_cannot_close_historical_session_normally(self):

        self.assert_historical_closing_rejected(
            self.cashier,
        )

    def test_rejected_closing_creates_no_records(self):

        session = self.prepare_historical_session()

        count_before = CashCount.objects.count()
        movement_before = CashTransaction.objects.count()

        with self.assertRaises(InvalidCashSessionError):

            close_cash_session(
                user=self.owner,
                session_id=session.pk,
            )

        self.assertEqual(
            CashCount.objects.count(),
            count_before,
        )

        self.assertEqual(
            CashTransaction.objects.count(),
            movement_before,
        )

    def test_historical_session_remains_readable(self):

        session = self.prepare_historical_session()

        result = get_cash_session(
            user=self.owner,
            session_id=session.pk,
        )

        self.assertEqual(result.pk, session.pk)

    def test_historical_date_filter_remains_available(self):

        session = self.prepare_historical_session()

        results = list_cash_sessions(
            user=self.owner,
            register_id=session.register_id,
            business_date=session.business_date,
        )

        self.assertEqual(
            [item.pk for item in results],
            [session.pk],
        )
