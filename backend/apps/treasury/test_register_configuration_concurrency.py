from concurrent.futures import ThreadPoolExecutor
from queue import Queue
from time import monotonic, sleep

from django.db import (
    IntegrityError,
    close_old_connections,
    connection,
    connections,
    transaction,
)
from django.test import TransactionTestCase

from apps.accounting.models import Account

from .models import (
    CashRegister,
    CashRegisterAccount,
    CashSession,
)
from .test_models import TreasuryFixtures


class RegisterConfigurationConcurrencyTests(TransactionTestCase):

    def setUp(self):

        super().setUp()

        TreasuryFixtures.setUpTestData.__func__(self)

        self.configuration_register = CashRegister.objects.create(
            code="CONFIG-CONCURRENT",
            name_en="Concurrent Register",
            name_fa="Concurrent Register",
        )

        account = Account.objects.create(
            code="TEST-CONCURRENT-AFN",
            name_en="Concurrent Cash",
            name_fa="Concurrent Cash",
            account_type="asset",
            currency=self.afn,
            is_postable=True,
        )

        CashRegisterAccount.objects.create(
            register=self.configuration_register,
            currency=self.afn,
            account=account,
        )

    def create_session(self):

        return CashSession.objects.create(
            register_id=self.configuration_register.pk,
            business_date=self.today,
            opened_by_id=self.owner.pk,
            status="open",
        ).pk

    def create_mapping(self):

        return CashRegisterAccount.objects.create(
            register_id=self.configuration_register.pk,
            currency_id=self.usd.pk,
            account_id=self.usd_cash.pk,
            is_active=True,
        ).pk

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

                    cursor.execute("SELECT pg_backend_pid()")

                    worker_pid.put(cursor.fetchone()[0])

                result = operation()

            return ("success", result)

        except IntegrityError as exc:

            return ("rejected", str(exc))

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
            "Concurrent operation did not wait for the register lock."
        )

    def test_session_opening_blocks_mapping_creation(self):

        worker_pid = Queue()

        with ThreadPoolExecutor(max_workers=1) as executor:

            with transaction.atomic():

                self.create_session()

                future = executor.submit(
                    self.run_worker,
                    self.create_mapping,
                    worker_pid,
                )

                self.assert_worker_blocked(
                    worker_pid.get(timeout=10)
                )

            status, result = future.result(timeout=25)

        self.assertEqual(status, "rejected")

        self.assertIn(
            "Register currency configuration cannot change during an open session.",
            result,
        )

        self.assertFalse(
            CashRegisterAccount.objects.filter(
                register=self.configuration_register,
                currency=self.usd,
            ).exists()
        )

        self.assertTrue(
            CashSession.objects.filter(
                register=self.configuration_register,
                status="open",
            ).exists()
        )

    def test_mapping_creation_blocks_session_opening(self):

        worker_pid = Queue()

        with ThreadPoolExecutor(max_workers=1) as executor:

            with transaction.atomic():

                self.create_mapping()

                future = executor.submit(
                    self.run_worker,
                    self.create_session,
                    worker_pid,
                )

                self.assert_worker_blocked(
                    worker_pid.get(timeout=10)
                )

            status, result = future.result(timeout=25)

        self.assertEqual(status, "success")

        self.assertTrue(
            CashSession.objects.filter(
                pk=result,
                register=self.configuration_register,
                status="open",
            ).exists()
        )

        self.assertEqual(
            CashRegisterAccount.objects.filter(
                register=self.configuration_register,
                is_active=True,
            ).count(),
            2,
        )
