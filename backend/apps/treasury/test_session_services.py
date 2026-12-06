from datetime import timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.utils import timezone

from apps.accounting.models import Account, JournalEntry

from .models import CashRegister, CashRegisterAccount, CashSession
from .test_models import TreasuryFixtures
from .migration_test_base import TreasuryMigrationTestCase

from .services.sessions import (
    open_cash_session,
    get_cash_session,
    get_open_cash_session,
    list_cash_sessions,
)

from .services.exceptions import (
    TreasuryPermissionError,
    TreasuryValidationError,
    CashRegisterNotFoundError,
    CashSessionNotFoundError,
    InactiveCashRegisterError,
    SessionAlreadyOpenError,
    DuplicateDailySessionError,
)


User = get_user_model()


class CashSessionServiceTests(TreasuryFixtures):

    @classmethod
    def setUpTestData(cls):

        super().setUpTestData()

        cls.new_register = CashRegister.objects.create(
            code="SESSION-TEST",
            name_en="Session Test Register",
            name_fa="Session Test Register",
        )

        cls.session_account = Account.objects.create(
            code="TEST-SESSION-AFN",
            name_en="Session Cash Account",
            name_fa="Session Cash Account",
            account_type="asset",
            currency=cls.afn,
            is_postable=True,
        )

        cls.session_mapping = CashRegisterAccount.objects.create(
            register=cls.new_register,
            currency=cls.afn,
            account=cls.session_account,
            is_active=True,
        )

        cls.manager = User.objects.create_user(
            username="session_manager",
            password="test-password",
            role="manager",
        )

        cls.cashier = User.objects.create_user(
            username="session_cashier",
            password="test-password",
            role="cashier",
        )

        cls.accountant = User.objects.create_user(
            username="session_accountant",
            password="test-password",
            role="accountant",
        )

    def open_session(self, **overrides):

        data = {
            "user": self.owner,
            "register_id": self.new_register.pk,
            "business_date": self.today,
        }

        data.update(overrides)

        return open_cash_session(**data)

    def test_owner_can_open_session(self):

        session = self.open_session()

        self.assertEqual(session.status, "open")
        self.assertEqual(session.opened_by_id, self.owner.pk)
        self.assertEqual(session.business_date, self.today)
        self.assertIsNone(session.closed_at)
        self.assertIsNone(session.closed_by_id)

    def test_manager_can_open_session(self):

        session = self.open_session(user=self.manager)

        self.assertEqual(
            session.opened_by_id,
            self.manager.pk,
        )

    def test_cashier_can_open_session(self):

        session = self.open_session(user=self.cashier)

        self.assertEqual(
            session.opened_by_id,
            self.cashier.pk,
        )

    def test_accountant_cannot_open_session(self):

        with self.assertRaises(TreasuryPermissionError):

            self.open_session(user=self.accountant)

    def test_anonymous_cannot_open_session(self):

        with self.assertRaises(TreasuryPermissionError):

            self.open_session(user=AnonymousUser())

    def test_inactive_user_rejected(self):

        User.objects.filter(
            pk=self.cashier.pk,
        ).update(is_active=False)

        with self.assertRaises(TreasuryPermissionError):

            self.open_session(user=self.cashier)

    def test_changed_user_role_rejected(self):

        User.objects.filter(
            pk=self.cashier.pk,
        ).update(role="accountant")

        with self.assertRaises(TreasuryPermissionError):

            self.open_session(user=self.cashier)

    def test_invalid_register_id_rejected(self):

        for value in (0, -1, True, "1", None):

            with self.subTest(value=value):

                with self.assertRaises(TreasuryValidationError):

                    self.open_session(register_id=value)

    def test_missing_register_rejected(self):

        with self.assertRaises(CashRegisterNotFoundError):

            self.open_session(register_id=999999999)

    def test_inactive_register_rejected(self):

        self.new_register.is_active = False

        self.new_register.save(
            update_fields=["is_active"],
        )

        with self.assertRaises(InactiveCashRegisterError):

            self.open_session()

    def test_future_date_rejected(self):

        with self.assertRaises(TreasuryValidationError):

            self.open_session(
                business_date=self.today + timedelta(days=1),
            )

    def test_default_business_date(self):

        session = self.open_session(business_date=None)

        self.assertEqual(
            session.business_date,
            timezone.localdate(),
        )

    def test_past_business_date_rejected(self):

        past_date = self.today - timedelta(days=1)

        with self.assertRaisesMessage(
            TreasuryValidationError,
            "Cash sessions can only be opened "
            "for the current business date.",
        ):

            self.open_session(
                business_date=past_date,
            )

        self.assertFalse(
            CashSession.objects.filter(
                register=self.new_register,
            ).exists()
        )

    def test_invalid_business_date_rejected(self):

        with self.assertRaises(TreasuryValidationError):

            self.open_session(business_date="2026-12-02")

    def test_duplicate_open_session_rejected(self):

        self.open_session()

        with self.assertRaises(SessionAlreadyOpenError):

            self.open_session()

    def test_closed_daily_session_cannot_be_recreated(self):

        session = self.open_session()

        self.close_balanced_test_session(session)

        with self.assertRaises(DuplicateDailySessionError):

            self.open_session()

    def test_notes_are_trimmed(self):

        session = self.open_session(
            notes="  Opening session  ",
        )

        self.assertEqual(
            session.notes,
            "Opening session",
        )

    def test_long_notes_rejected(self):

        with self.assertRaises(TreasuryValidationError):

            self.open_session(notes="x" * 1001)

    def test_opening_creates_no_journal(self):

        original_count = JournalEntry.objects.count()

        self.open_session()

        self.assertEqual(
            JournalEntry.objects.count(),
            original_count,
        )

    def test_get_session(self):

        session = get_cash_session(
            user=self.owner,
            session_id=self.session.pk,
        )

        self.assertEqual(session.pk, self.session.pk)

    def test_get_missing_session_rejected(self):

        with self.assertRaises(CashSessionNotFoundError):

            get_cash_session(
                user=self.owner,
                session_id=999999999,
            )

    def test_get_open_session(self):

        session = get_open_cash_session(
            user=self.cashier,
            register_id=self.register.pk,
        )

        self.assertEqual(session.pk, self.session.pk)

    def test_missing_open_session_rejected(self):

        with self.assertRaises(CashSessionNotFoundError):

            get_open_cash_session(
                user=self.owner,
                register_id=self.new_register.pk,
            )

    def test_list_filters_by_register(self):

        results = list_cash_sessions(
            user=self.owner,
            register_id=self.register.pk,
        )

        self.assertEqual(
            [item.pk for item in results],
            [self.session.pk],
        )

    def test_list_filters_by_status(self):

        results = list_cash_sessions(
            user=self.owner,
            status="open",
        )

        self.assertTrue(results)

        self.assertTrue(
            all(item.status == "open" for item in results)
        )

    def test_list_filters_by_date(self):

        results = list_cash_sessions(
            user=self.owner,
            business_date=self.today,
        )

        self.assertTrue(results)

        self.assertTrue(
            all(
                item.business_date == self.today
                for item in results
            )
        )

    def test_invalid_status_filter_rejected(self):

        with self.assertRaises(TreasuryValidationError):

            list_cash_sessions(
                user=self.owner,
                status="invalid",
            )

    def test_all_view_roles_allowed(self):

        for user in (
            self.owner,
            self.manager,
            self.cashier,
            self.accountant,
        ):

            with self.subTest(role=user.role):

                session = get_cash_session(
                    user=user,
                    session_id=self.session.pk,
                )

                self.assertEqual(
                    session.pk,
                    self.session.pk,
                )

    def test_anonymous_cannot_list_sessions(self):

        with self.assertRaises(TreasuryPermissionError):

            list_cash_sessions(
                user=AnonymousUser(),
            )

    def test_register_without_mapping_rejected(self):

        register = CashRegister.objects.create(
            code="EMPTY-REGISTER",
            name_en="Empty Register",
            name_fa="Empty Register",
        )

        with self.assertRaisesMessage(
            TreasuryValidationError,
            "The cash register requires at least "
            "one active currency account.",
        ):

            self.open_session(register_id=register.pk)

    def test_inactive_mapping_rejected(self):

        self.session_mapping.is_active = False

        self.session_mapping.save(
            update_fields=["is_active"],
        )

        with self.assertRaises(TreasuryValidationError):

            self.open_session()

    def test_inactive_ledger_account_rejected(self):

        self.session_account.is_active = False

        self.session_account.save(
            update_fields=["is_active"],
        )

        with self.assertRaises(TreasuryValidationError):

            self.open_session()

    def test_inactive_currency_rejected(self):

        self.afn.is_active = False

        self.afn.save(
            update_fields=["is_active"],
        )

        with self.assertRaises(TreasuryValidationError):

            self.open_session()

    def test_invalid_mapping_creates_no_session(self):

        self.session_mapping.is_active = False

        self.session_mapping.save(
            update_fields=["is_active"],
        )

        with self.assertRaises(TreasuryValidationError):

            self.open_session()

        self.assertFalse(
            CashSession.objects.filter(
                register=self.new_register,
            ).exists()
        )


class HistoricalSessionServiceTests(TreasuryMigrationTestCase):

    def setUp(self):

        super().setUp()

        TreasuryFixtures.setUpTestData.__func__(self)

        self.new_register = CashRegister.objects.create(
            code="HISTORICAL-SESSION",
            name_en="Historical Session Register",
            name_fa="Historical Session Register",
        )

        self.session_account = Account.objects.create(
            code="TEST-HISTORICAL-SESSION-AFN",
            name_en="Historical Session Cash",
            name_fa="Historical Session Cash",
            account_type="asset",
            currency=self.afn,
            is_postable=True,
        )

        self.session_mapping = CashRegisterAccount.objects.create(
            register=self.new_register,
            currency=self.afn,
            account=self.session_account,
            is_active=True,
        )

    open_session = CashSessionServiceTests.open_session


    def test_historical_open_session_blocks_current_date(self):

        with self.historical_fixture_state():

            CashSession.objects.create(
                register=self.new_register,
                business_date=self.today - timedelta(days=1),
                opened_by=self.owner,
                status="open",
            )

        with self.assertRaisesMessage(
            SessionAlreadyOpenError,
            "Management recovery is required.",
        ):

            self.open_session()
