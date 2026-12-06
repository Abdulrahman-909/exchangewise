from decimal import Decimal

from django.test import TransactionTestCase

from .models import CashCount, CashSession

from .services.counts import (
    record_opening_count,
    record_closing_count,
)

from .services.sessions import close_cash_session

from .services.exceptions import (
    DuplicateCashCountError,
    SessionAlreadyClosedError,
    SessionNotOpenError,
    TreasuryValidationError,
)

from .test_financial_concurrency import (
    TreasuryConcurrencyMixin,
    cash_in,
)


class TreasurySessionConcurrencyTests(
    TreasuryConcurrencyMixin,
    TransactionTestCase,
):

    def run_worker(self, operation, worker_pid):

        try:

            return super().run_worker(
                operation,
                worker_pid,
            )

        except DuplicateCashCountError:

            return ("duplicate_count", None)

        except SessionAlreadyClosedError:

            return ("already_closed", None)

        except SessionNotOpenError:

            return ("session_not_open", None)

        except TreasuryValidationError:

            return ("validation_error", None)

    def closing_count(self, user=None):

        return record_closing_count(
            user=user or self.owner,
            session_id=self.session.pk,
            register_account_id=self.register_account.pk,
            counted_amount="1000.00",
        )

    def test_concurrent_closing_counts(self):

        first_id, second = self.run_competing_operations(
            lambda: self.closing_count(self.owner),
            lambda: self.closing_count(self.manager),
        )

        self.assertEqual(
            second[0],
            "duplicate_count",
        )

        self.assertEqual(
            CashCount.objects.filter(
                session=self.session,
                register_account=self.register_account,
                count_type="closing",
            ).count(),
            1,
        )

    def test_concurrent_session_closure(self):

        self.closing_count()

        first_id, second = self.run_competing_operations(
            lambda: close_cash_session(
                user=self.owner,
                session_id=self.session.pk,
            ),
            lambda: close_cash_session(
                user=self.manager,
                session_id=self.session.pk,
            ),
        )

        self.assertEqual(
            second[0],
            "already_closed",
        )

        self.session.refresh_from_db()

        self.assertEqual(
            self.session.status,
            "closed",
        )

        self.assertEqual(
            self.session.closed_by_id,
            self.owner.pk,
        )

    def test_cash_movement_waits_for_session_closure(self):

        self.closing_count()

        payload = self.movement_payload(
            user=self.manager,
            amount="200.00",
        )

        first_id, second = self.run_competing_operations(
            lambda: close_cash_session(
                user=self.owner,
                session_id=self.session.pk,
            ),
            lambda: cash_in(**payload),
        )

        self.assertEqual(
            second[0],
            "session_not_open",
        )

        self.assertEqual(
            self.balance(self.register_account),
            Decimal("1000.00"),
        )

        self.assert_ledger_counts(1)

    def test_cash_movement_waits_for_closing_count(self):

        payload = self.movement_payload(
            user=self.manager,
            amount="200.00",
        )

        first_id, second = self.run_competing_operations(
            lambda: self.closing_count(self.owner),
            lambda: cash_in(**payload),
        )

        self.assertEqual(
            second[0],
            "validation_error",
        )

        self.assertEqual(
            self.balance(self.register_account),
            Decimal("1000.00"),
        )

        self.assert_ledger_counts(1)
