from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from queue import Queue
from time import monotonic, sleep
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.db import (
    close_old_connections,
    connection,
    connections,
    transaction,
)
from django.test import TransactionTestCase

from apps.accounting.models import Account, JournalEntry

from .models import CashRegisterAccount, CashTransaction
from .test_models import TreasuryFixtures

from .services.transactions import (
    cash_in,
    cash_out,
    cash_transfer,
)

from .services.balances import get_register_account_balance

from .services.exceptions import (
    DuplicateCashTransactionError,
    InsufficientCashBalanceError,
)


User = get_user_model()


class TreasuryConcurrencyMixin:

    def configure_test_registers(self):

        self.second_cash = Account.objects.create(
            code="CONCURRENT-CASH-AFN",
            name_en="Concurrent Cash",
            name_fa="Concurrent Cash",
            account_type="asset",
            currency=self.afn,
            is_postable=True,
        )

        self.second_mapping = CashRegisterAccount.objects.create(
            register=self.second_register,
            currency=self.afn,
            account=self.second_cash,
        )

    prepare_test_opening_counts = (
        TreasuryFixtures.prepare_test_opening_counts
    )

    def setUp(self):

        super().setUp()

        TreasuryFixtures.setUpTestData.__func__(self)

        self.manager = User.objects.create_user(
            username="concurrent_manager",
            role="manager",
        )

        self.prepare_test_opening_counts()
        self.prepare_test_opening_counts(
            self.second_session
        )

        cash_in(**self.movement_payload(
            amount="1000.00",
        ))

    def movement_payload(self, **overrides):

        data = {
            "user": self.owner,
            "session_id": self.session.pk,
            "register_account_id": self.register_account.pk,
            "counterpart_account_id": self.capital.pk,
            "amount": "100.00",
            "description": "Concurrency test",
            "reference": uuid4(),
        }

        data.update(overrides)

        return data

    def transfer_payload(self, **overrides):

        data = {
            "user": self.owner,
            "source_session_id": self.session.pk,
            "destination_session_id": self.second_session.pk,
            "source_register_account_id": self.register_account.pk,
            "destination_register_account_id": self.second_mapping.pk,
            "amount": "100.00",
            "description": "Concurrent transfer",
            "reference": uuid4(),
        }

        data.update(overrides)

        return data

    def balance(self, mapping):

        return get_register_account_balance(
            user=self.owner,
            register_account_id=mapping.pk,
        )["balance"]

    def run_worker(self, operation, worker_pid):

        close_old_connections()

        try:

            with transaction.atomic():

                with connection.cursor() as cursor:

                    cursor.execute(
                        "SET LOCAL lock_timeout = '15s'"
                    )

                    cursor.execute(
                        "SET LOCAL statement_timeout = '20s'"
                    )

                    cursor.execute(
                        "SELECT pg_backend_pid()"
                    )

                    worker_pid.put(cursor.fetchone()[0])

                result = operation()

            return ("success", result.pk)

        except InsufficientCashBalanceError:

            return ("insufficient_balance", None)

        except DuplicateCashTransactionError:

            return ("duplicate_reference", None)

        finally:

            connections.close_all()

    def assert_worker_blocked(self, pid):

        deadline = monotonic() + 5

        while monotonic() < deadline:

            with connection.cursor() as cursor:

                cursor.execute(
                    """
                    SELECT pg_backend_pid() =
                           ANY(pg_blocking_pids(%s))
                    """,
                    [pid],
                )

                if cursor.fetchone()[0]:
                    return

            sleep(0.02)

        self.fail(
            "Concurrent operation did not wait for the lock."
        )

    def run_competing_operations(
        self,
        first_operation,
        second_operation,
    ):

        worker_pid = Queue()

        with ThreadPoolExecutor(max_workers=1) as executor:

            with transaction.atomic():

                first = first_operation()

                future = executor.submit(
                    self.run_worker,
                    second_operation,
                    worker_pid,
                )

                self.assert_worker_blocked(
                    worker_pid.get(timeout=10)
                )

            second = future.result(timeout=25)

        return first.pk, second

    def assert_ledger_counts(self, expected):

        self.assertEqual(
            CashTransaction.objects.count(),
            expected,
        )

        self.assertEqual(
            JournalEntry.objects.filter(
                source_type="treasury",
                status="posted",
            ).count(),
            expected,
        )


class TreasuryFinancialConcurrencyTests(
    TreasuryConcurrencyMixin,
    TransactionTestCase,
):

    def test_concurrent_withdrawals_cannot_overdraw(self):

        first_payload = self.movement_payload(
            amount="700.00",
        )

        second_payload = self.movement_payload(
            user=self.manager,
            amount="700.00",
        )

        first_id, second = self.run_competing_operations(
            lambda: cash_out(**first_payload),
            lambda: cash_out(**second_payload),
        )

        self.assertEqual(
            second[0],
            "insufficient_balance",
        )

        self.assertEqual(
            self.balance(self.register_account),
            Decimal("300.00"),
        )

        self.assert_ledger_counts(2)

    def test_concurrent_identical_deposits(self):

        payload = self.movement_payload(
            amount="500.00",
        )

        first_id, second = self.run_competing_operations(
            lambda: cash_in(**payload),
            lambda: cash_in(**payload),
        )

        self.assertEqual(
            second,
            ("success", first_id),
        )

        self.assertEqual(
            self.balance(self.register_account),
            Decimal("1500.00"),
        )

        self.assert_ledger_counts(2)

    def test_concurrent_conflicting_references(self):

        first_payload = self.movement_payload(
            amount="500.00",
        )

        second_payload = {
            **first_payload,
            "user": self.manager,
            "amount": "600.00",
        }

        first_id, second = self.run_competing_operations(
            lambda: cash_in(**first_payload),
            lambda: cash_in(**second_payload),
        )

        self.assertEqual(
            second[0],
            "duplicate_reference",
        )

        self.assertEqual(
            self.balance(self.register_account),
            Decimal("1500.00"),
        )

        self.assert_ledger_counts(2)

    def test_concurrent_identical_transfers(self):

        payload = self.transfer_payload(
            amount="400.00",
        )

        first_id, second = self.run_competing_operations(
            lambda: cash_transfer(**payload),
            lambda: cash_transfer(**payload),
        )

        self.assertEqual(
            second,
            ("success", first_id),
        )

        self.assertEqual(
            self.balance(self.register_account),
            Decimal("600.00"),
        )

        self.assertEqual(
            self.balance(self.second_mapping),
            Decimal("400.00"),
        )

        self.assert_ledger_counts(2)

    def test_concurrent_transfers_cannot_overdraw(self):

        first_payload = self.transfer_payload(
            amount="700.00",
        )

        second_payload = self.transfer_payload(
            user=self.manager,
            amount="700.00",
        )

        first_id, second = self.run_competing_operations(
            lambda: cash_transfer(**first_payload),
            lambda: cash_transfer(**second_payload),
        )

        self.assertEqual(
            second[0],
            "insufficient_balance",
        )

        self.assertEqual(
            self.balance(self.register_account),
            Decimal("300.00"),
        )

        self.assertEqual(
            self.balance(self.second_mapping),
            Decimal("700.00"),
        )

        self.assert_ledger_counts(2)

    def test_concurrent_opposite_direction_transfers(self):

        cash_in(**self.movement_payload(
            session_id=self.second_session.pk,
            register_account_id=self.second_mapping.pk,
            amount="500.00",
        ))

        first_payload = self.transfer_payload(
            amount="300.00",
        )

        second_payload = self.transfer_payload(
            user=self.manager,
            source_session_id=self.second_session.pk,
            destination_session_id=self.session.pk,
            source_register_account_id=self.second_mapping.pk,
            destination_register_account_id=self.register_account.pk,
            amount="200.00",
        )

        first_id, second = self.run_competing_operations(
            lambda: cash_transfer(**first_payload),
            lambda: cash_transfer(**second_payload),
        )

        self.assertEqual(second[0], "success")

        self.assertEqual(
            self.balance(self.register_account),
            Decimal("900.00"),
        )

        self.assertEqual(
            self.balance(self.second_mapping),
            Decimal("600.00"),
        )

        self.assert_ledger_counts(4)
