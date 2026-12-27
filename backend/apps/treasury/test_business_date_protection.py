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

    def prepare_recovery_session(self, existing_types=()):

        from unittest.mock import patch
        from .models import CashRegisterAccount

        with self.historical_fixture_state():

            session = self.create_historical_session()

            mapping = CashRegisterAccount.objects.get(
                register_id=session.register_id,
            )

            for count_type in existing_types:

                with patch(
                    "django.utils.timezone.now",
                    return_value=session.opened_at + timedelta(minutes=1),
                ):

                    CashCount.objects.create(
                        session=session,
                        register_account=mapping,
                        count_type=count_type,
                        expected_amount=0,
                        counted_amount=0,
                        counted_by=self.owner,
                    )

        return session, mapping

    def test_owner_recovers_complete_historical_session(self):

        from .models import HistoricalSessionRecovery
        from .services.historical_recovery import recover_historical_session

        session, mapping = self.prepare_recovery_session(
            ("opening", "closing"),
        )

        before = list(
            CashCount.objects.filter(session=session)
            .order_by("pk").values()
        )

        result = recover_historical_session(
            user=self.owner,
            session_id=session.pk,
            reason="Test delayed closure",
        )

        audit = HistoricalSessionRecovery.objects.get(session=session)

        self.assertEqual(result.status, "closed")
        self.assertEqual(result.business_date, session.business_date)
        self.assertEqual(audit.recovered_by_id, self.owner.pk)
        self.assertGreaterEqual(result.closed_at, audit.created_at)

        self.assertEqual(
            before,
            list(
                CashCount.objects.filter(session=session)
                .order_by("pk").values()
            ),
        )

    def test_manager_recovers_missing_closing_count(self):

        from django.utils import timezone
        from .services.historical_recovery import recover_historical_session

        session, mapping = self.prepare_recovery_session(
            ("opening",),
        )

        result = recover_historical_session(
            user=self.manager,
            session_id=session.pk,
            reason="Test missed closing count",
            counts={
                (mapping.pk, "closing"): {
                    "amount": "0",
                    "evidence": "Test physical cash observation",
                },
            },
        )

        count = CashCount.objects.get(
            session=session,
            count_type="closing",
        )

        self.assertEqual(result.status, "closed")
        self.assertEqual(count.counted_by_id, self.manager.pk)
        self.assertEqual(timezone.localdate(count.counted_at),
                         timezone.localdate())
        self.assertIn("Historical recovery:", count.notes)

    def test_empty_session_recovery_requires_explicit_counts(self):

        from .services.historical_recovery import recover_historical_session

        session, mapping = self.prepare_recovery_session()

        result = recover_historical_session(
            user=self.owner,
            session_id=session.pk,
            reason="Test empty historical register",
            counts={
                (mapping.pk, "opening"): {
                    "amount": "0",
                    "evidence": "Fictional documented opening amount",
                },
                (mapping.pk, "closing"): {
                    "amount": "0",
                    "evidence": "Fictional physical count",
                },
            },
        )

        self.assertEqual(result.status, "closed")
        self.assertFalse(result.has_discrepancy)
        self.assertEqual(
            CashCount.objects.filter(session=session).count(),
            2,
        )

    def test_cashier_cannot_recover_historical_session(self):

        from .models import HistoricalSessionRecovery
        from .services.exceptions import TreasuryPermissionError
        from .services.historical_recovery import recover_historical_session

        session, mapping = self.prepare_recovery_session()

        with self.assertRaises(TreasuryPermissionError):

            recover_historical_session(
                user=self.cashier,
                session_id=session.pk,
                reason="Unauthorized recovery",
            )

        self.assertFalse(
            HistoricalSessionRecovery.objects.filter(
                session=session,
            ).exists()
        )

    def test_missing_recovery_evidence_rolls_back(self):

        from .models import HistoricalSessionRecovery
        from .services.exceptions import TreasuryValidationError
        from .services.historical_recovery import recover_historical_session

        session, mapping = self.prepare_recovery_session()

        with self.assertRaises(TreasuryValidationError):

            recover_historical_session(
                user=self.owner,
                session_id=session.pk,
                reason="Test rollback",
                counts={
                    (mapping.pk, "opening"): {
                        "amount": "0",
                        "evidence": "Documented test amount",
                    },
                    (mapping.pk, "closing"): {
                        "amount": "0",
                        "evidence": "",
                    },
                },
            )

        session.refresh_from_db()

        self.assertEqual(session.status, "open")
        self.assertFalse(
            CashCount.objects.filter(session=session).exists()
        )
        self.assertFalse(
            HistoricalSessionRecovery.objects.filter(
                session=session,
            ).exists()
        )

    def test_recovery_cannot_replace_existing_counts(self):

        from .services.exceptions import TreasuryValidationError
        from .services.historical_recovery import recover_historical_session

        session, mapping = self.prepare_recovery_session(
            ("opening", "closing"),
        )

        with self.assertRaises(TreasuryValidationError):

            recover_historical_session(
                user=self.owner,
                session_id=session.pk,
                reason="Attempt to replace existing count",
                counts={
                    (mapping.pk, "opening"): {
                        "amount": "10",
                        "evidence": "Invalid replacement",
                    },
                },
            )

        self.assertEqual(
            CashCount.objects.get(
                session=session,
                count_type="opening",
            ).counted_amount,
            0,
        )

    def test_database_requires_atomic_recovery_completion(self):

        from django.db import IntegrityError, transaction
        from .models import HistoricalSessionRecovery

        session, mapping = self.prepare_recovery_session()

        with self.assertRaisesMessage(
            IntegrityError,
            "Historical recovery must close the session atomically.",
        ):

            with transaction.atomic():

                HistoricalSessionRecovery.objects.create(
                    session=session,
                    recovered_by=self.owner,
                    reason="Incomplete recovery test",
                )

        session.refresh_from_db()

        self.assertEqual(session.status, "open")
        self.assertFalse(
            HistoricalSessionRecovery.objects.filter(
                session=session,
            ).exists()
        )

    def test_recovery_discrepancy_requires_approval_reason(self):

        from .models import HistoricalSessionRecovery
        from .services.exceptions import TreasuryValidationError
        from .services.historical_recovery import recover_historical_session

        session, mapping = self.prepare_recovery_session(
            ("opening",),
        )

        data = {
            "user": self.manager,
            "session_id": session.pk,
            "reason": "Test delayed reconciliation",
            "counts": {
                (mapping.pk, "closing"): {
                    "amount": "10",
                    "evidence": "Fictional surplus observation",
                },
            },
        }

        with self.assertRaises(TreasuryValidationError):

            recover_historical_session(**data)

        self.assertFalse(
            HistoricalSessionRecovery.objects.filter(
                session=session,
            ).exists()
        )

        result = recover_historical_session(
            **data,
            discrepancy_reason="Test surplus investigated",
        )

        self.assertEqual(result.status, "closed")
        self.assertTrue(result.has_discrepancy)
        self.assertEqual(
            result.discrepancy_approved_by_id,
            self.manager.pk,
        )

    def test_recovery_audit_is_immutable(self):

        from django.db import IntegrityError, transaction
        from .models import HistoricalSessionRecovery
        from .services.historical_recovery import recover_historical_session

        session, mapping = self.prepare_recovery_session(
            ("opening", "closing"),
        )

        recover_historical_session(
            user=self.owner,
            session_id=session.pk,
            reason="Test immutable audit",
        )

        with self.assertRaises(IntegrityError):

            with transaction.atomic():

                HistoricalSessionRecovery.objects.filter(
                    session=session,
                ).update(reason="Modified reason")

    def test_recovery_command_success(self):

        from io import StringIO
        from unittest.mock import patch
        from django.core.management import call_command
        from .models import HistoricalSessionRecovery

        session, mapping = self.prepare_recovery_session(
            ("opening", "closing"),
        )

        output = StringIO()

        with patch(
            "apps.treasury.management.commands.recover_cash_session.getpass",
            return_value="test-password",
        ):

            call_command(
                "recover_cash_session",
                "--session-id", str(session.pk),
                "--username", self.manager.username,
                "--reason", "Test management recovery",
                "--confirm",
                stdout=output,
            )

        session.refresh_from_db()

        self.assertEqual(session.status, "closed")
        self.assertEqual(session.closed_by_id, self.manager.pk)
        self.assertTrue(
            HistoricalSessionRecovery.objects.filter(
                session=session,
            ).exists()
        )
        self.assertIn("recovered successfully", output.getvalue())

    def test_recovery_command_rejects_wrong_password(self):

        from unittest.mock import patch
        from django.core.management import call_command, CommandError
        from .models import HistoricalSessionRecovery

        session, mapping = self.prepare_recovery_session(
            ("opening", "closing"),
        )

        with patch(
            "apps.treasury.management.commands.recover_cash_session.getpass",
            return_value="incorrect-password",
        ):

            with self.assertRaisesMessage(
                CommandError,
                "Management authentication failed.",
            ):

                call_command(
                    "recover_cash_session",
                    "--session-id", str(session.pk),
                    "--username", self.manager.username,
                    "--reason", "Test invalid authentication",
                    "--confirm",
                )

        session.refresh_from_db()

        self.assertEqual(session.status, "open")
        self.assertFalse(
            HistoricalSessionRecovery.objects.filter(
                session=session,
            ).exists()
        )

    def test_recovery_command_requires_confirmation(self):

        from django.core.management import call_command, CommandError

        session, mapping = self.prepare_recovery_session()

        with self.assertRaisesMessage(
            CommandError,
            "Explicit --confirm is required.",
        ):

            call_command(
                "recover_cash_session",
                "--session-id", str(session.pk),
                "--username", self.manager.username,
                "--reason", "Test missing confirmation",
            )

        session.refresh_from_db()

        self.assertEqual(session.status, "open")
