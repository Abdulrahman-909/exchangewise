from decimal import Decimal

from django.contrib.auth import get_user_model

from .models import CashCount
from .test_models import TreasuryFixtures

from .services.sessions import close_cash_session

from .services.counts import (
    record_opening_count,
    record_closing_count,
)

from .services.exceptions import (
    MissingCashCountError,
    TreasuryPermissionError,
    TreasuryValidationError,
    SessionAlreadyClosedError,
    CashSessionNotFoundError,
)


class SessionClosingServiceTests(TreasuryFixtures):

    @classmethod
    def setUpTestData(cls):

        super().setUpTestData()

        User = get_user_model()

        for role in ("manager", "cashier", "accountant"):

            user = User.objects.create_user(
                username=f"closing_service_{role}",
                password="test-password",
                role=role,
            )

            setattr(cls, role, user)

    def close_session(self, *, user=None, reason=""):

        return close_cash_session(
            user=user or self.owner,
            session_id=self.session.pk,
            discrepancy_reason=reason,
        )

    def prepare_counts(
        self,
        *,
        opening_amount="0",
        closing_amount="0",
    ):

        record_opening_count(
            user=self.owner,
            session_id=self.session.pk,
            register_account_id=self.register_account.pk,
            counted_amount=opening_amount,
        )

        record_closing_count(
            user=self.owner,
            session_id=self.session.pk,
            register_account_id=self.register_account.pk,
            counted_amount=closing_amount,
        )

    def assert_session_open(self):

        self.session.refresh_from_db()

        self.assertEqual(self.session.status, "open")
        self.assertIsNone(self.session.closed_at)
        self.assertIsNone(self.session.closed_by_id)
        self.assertFalse(self.session.has_discrepancy)
        self.assertEqual(self.session.discrepancy_reason, "")
        self.assertIsNone(
            self.session.discrepancy_approved_by_id
        )
        self.assertIsNone(
            self.session.discrepancy_approved_at
        )

    def test_balanced_owner_closure(self):

        self.prepare_counts()

        result = self.close_session()

        self.assertEqual(result.status, "closed")
        self.assertEqual(result.closed_by_id, self.owner.pk)
        self.assertIsNotNone(result.closed_at)
        self.assertFalse(result.has_discrepancy)

    def test_balanced_cashier_closure(self):

        self.prepare_counts()

        result = self.close_session(user=self.cashier)

        self.assertEqual(result.status, "closed")
        self.assertEqual(result.closed_by_id, self.cashier.pk)
        self.assertFalse(result.has_discrepancy)

    def test_missing_opening_count_rejected(self):

        with self.assertRaises(MissingCashCountError):

            self.close_session()

        self.assert_session_open()

    def test_missing_closing_count_rejected(self):

        self.prepare_test_opening_counts()

        with self.assertRaises(MissingCashCountError):

            self.close_session()

        self.assert_session_open()

    def test_manager_discrepancy_approval(self):

        self.prepare_counts(closing_amount="100")

        result = self.close_session(
            user=self.manager,
            reason="Verified cash surplus",
        )

        self.assertEqual(result.status, "closed")
        self.assertTrue(result.has_discrepancy)

        self.assertEqual(
            result.discrepancy_approved_by_id,
            self.manager.pk,
        )

        self.assertEqual(
            result.discrepancy_reason,
            "Verified cash surplus",
        )

        self.assertEqual(
            result.discrepancy_approved_at,
            result.closed_at,
        )

    def test_opening_only_discrepancy_detected(self):

        self.prepare_counts(
            opening_amount="100",
            closing_amount="0",
        )

        result = self.close_session(
            reason="Verified opening difference",
        )

        self.assertEqual(result.status, "closed")
        self.assertTrue(result.has_discrepancy)

    def test_cashier_discrepancy_rejected(self):

        self.prepare_counts(closing_amount="100")

        with self.assertRaises(TreasuryPermissionError):

            self.close_session(
                user=self.cashier,
                reason="Cash surplus",
            )

        self.assert_session_open()

    def test_discrepancy_without_reason_rejected(self):

        self.prepare_counts(closing_amount="100")

        with self.assertRaises(TreasuryValidationError):

            self.close_session()

        self.assert_session_open()

    def test_whitespace_reason_rejected(self):

        self.prepare_counts(closing_amount="100")

        with self.assertRaises(TreasuryValidationError):

            self.close_session(reason="   ")

        self.assert_session_open()

    def test_balanced_session_with_reason_rejected(self):

        self.prepare_counts()

        with self.assertRaises(TreasuryValidationError):

            self.close_session(
                reason="Unnecessary reason",
            )

        self.assert_session_open()

    def test_accountant_closure_rejected(self):

        self.prepare_counts()

        with self.assertRaises(TreasuryPermissionError):

            self.close_session(user=self.accountant)

        self.assert_session_open()

    def test_inactive_user_rejected(self):

        self.prepare_counts()

        type(self.cashier).objects.filter(
            pk=self.cashier.pk,
        ).update(is_active=False)

        with self.assertRaises(TreasuryPermissionError):

            self.close_session(user=self.cashier)

        self.assert_session_open()

    def test_repeated_closure_rejected(self):

        self.prepare_counts()

        first = self.close_session()

        with self.assertRaises(SessionAlreadyClosedError):

            self.close_session()

        self.session.refresh_from_db()

        self.assertEqual(self.session.status, "closed")
        self.assertEqual(
            self.session.closed_at,
            first.closed_at,
        )

    def test_nonexistent_session_rejected(self):

        with self.assertRaises(CashSessionNotFoundError):

            close_cash_session(
                user=self.owner,
                session_id=999999999,
            )

    def test_invalid_session_id_rejected(self):

        with self.assertRaises(TreasuryValidationError):

            close_cash_session(
                user=self.owner,
                session_id=0,
            )

    def test_failed_closure_preserves_cash_counts(self):

        self.prepare_counts(closing_amount="100")

        before = list(
            CashCount.objects.filter(
                session=self.session,
            ).order_by("pk").values_list(
                "pk",
                "expected_amount",
                "counted_amount",
            )
        )

        with self.assertRaises(TreasuryPermissionError):

            self.close_session(
                user=self.cashier,
                reason="Cash difference",
            )

        after = list(
            CashCount.objects.filter(
                session=self.session,
            ).order_by("pk").values_list(
                "pk",
                "expected_amount",
                "counted_amount",
            )
        )

        self.assertEqual(before, after)
        self.assertEqual(len(after), 2)
        self.assert_session_open()
