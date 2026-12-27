from decimal import Decimal
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.db import IntegrityError
from django.test import TransactionTestCase
from django.utils import timezone

from apps.accounting.models import Account, JournalEntry
from apps.currencies.models import ExchangeRate
from apps.exchange.models import ExchangeTransaction
from apps.treasury.models import CashTransaction, CashRegisterAccount
from apps.treasury.test_models import TreasuryFixtures

from apps.treasury.services.transactions import cash_in
from apps.treasury.services.balances import (
    get_register_account_balance,
)
from apps.treasury.services.exceptions import (
    InsufficientCashBalanceError,
)

from apps.exchange.services.calculations import (
    ExchangeCalculationError,
)
from apps.exchange.services.transactions import (
    execute_exchange,
    ExchangeConflictError,
    ExchangePermissionError,
)


class ExchangeIntegrationTests(TransactionTestCase):

    prepare_test_opening_counts = (
        TreasuryFixtures.prepare_test_opening_counts
    )

    def configure_test_registers(self):

        self.usd_mapping = CashRegisterAccount.objects.create(
            register=self.register,
            currency=self.usd,
            account=self.usd_cash,
        )

    def setUp(self):
        super().setUp()

        TreasuryFixtures.setUpTestData.__func__(self)

        self.prepare_test_opening_counts()

        self.clearing_parent = Account.objects.create(
            code="1400",
            name_en="FX Clearing",
            name_fa="FX Clearing",
            account_type="asset",
            is_system=True,
            is_postable=False,
        )

        self.clearing = {}

        for currency in (self.afn, self.usd):
            self.clearing[currency.code] = Account.objects.create(
                code=f"1400-{currency.code}",
                name_en=f"FX Clearing {currency.code}",
                name_fa=f"FX Clearing {currency.code}",
                account_type="asset",
                currency=currency,
                parent=self.clearing_parent,
                is_system=True,
                is_postable=True,
            )

        self.rate = ExchangeRate.objects.create(
            base_currency=self.usd,
            quote_currency=self.afn,
            unit_quantity=1,
            buy_rate=Decimal("65"),
            sell_rate=Decimal("66"),
            effective_at=timezone.now(),
            created_by=self.owner,
        )

        self.reference = uuid4()

        cash_in(
            user=self.owner,
            reference=uuid4(),
            session_id=self.session.pk,
            register_account_id=self.register_account.pk,
            counterpart_account_id=self.capital.pk,
            amount="10000.00",
            description="Fictional test funding",
        )

    def exchange(self, **overrides):

        data = {
            "user": self.owner,
            "reference": self.reference,
            "transaction_type": "buy",
            "session_id": self.session.pk,
            "exchange_rate_id": self.rate.pk,
            "base_amount": Decimal("100"),
        }

        data.update(overrides)

        return execute_exchange(**data)

    def balance(self, mapping):

        return get_register_account_balance(
            user=self.owner,
            register_account_id=mapping.pk,
        )["balance"]

    def counts(self):

        return (
            ExchangeTransaction.objects.count(),
            CashTransaction.objects.count(),
            JournalEntry.objects.count(),
        )

    def test_buy_currency(self):

        result = self.exchange()

        self.assertEqual(
            result.quote_amount,
            Decimal("6500"),
        )

        self.assertEqual(
            result.incoming_movement.currency_id,
            self.usd.pk,
        )

        self.assertEqual(
            result.outgoing_movement.currency_id,
            self.afn.pk,
        )

        self.assertEqual(
            self.balance(self.usd_mapping),
            Decimal("100"),
        )

        self.assertEqual(
            self.balance(self.register_account),
            Decimal("3500"),
        )

    def test_sell_currency(self):

        self.exchange()

        result = self.exchange(
            reference=uuid4(),
            transaction_type="sell",
            base_amount=Decimal("50"),
        )

        self.assertEqual(
            result.quote_amount,
            Decimal("3300"),
        )

        self.assertEqual(
            self.balance(self.usd_mapping),
            Decimal("50"),
        )

        self.assertEqual(
            self.balance(self.register_account),
            Decimal("6800"),
        )

    def test_duplicate_request(self):

        first = self.exchange()
        before = self.counts()

        second = self.exchange()

        self.assertEqual(first.pk, second.pk)
        self.assertEqual(before, self.counts())

    def test_conflicting_reference(self):

        self.exchange()
        before = self.counts()

        with self.assertRaises(ExchangeConflictError):
            self.exchange(
                base_amount=Decimal("50"),
            )

        self.assertEqual(before, self.counts())

    def test_insufficient_balance_rolls_back(self):

        before = self.counts()

        with self.assertRaises(InsufficientCashBalanceError):
            self.exchange(
                base_amount=Decimal("1000"),
            )

        self.assertEqual(before, self.counts())

        self.assertEqual(
            self.balance(self.usd_mapping),
            Decimal("0"),
        )

        self.assertEqual(
            self.balance(self.register_account),
            Decimal("10000"),
        )

    def test_outdated_rate_rejected(self):

        ExchangeRate.objects.create(
            base_currency=self.usd,
            quote_currency=self.afn,
            unit_quantity=1,
            buy_rate=Decimal("67"),
            sell_rate=Decimal("68"),
            effective_at=timezone.now(),
            created_by=self.owner,
        )

        before = self.counts()

        with self.assertRaises(ExchangeConflictError):
            self.exchange()

        self.assertEqual(before, self.counts())

    def test_cashier_rejected(self):

        cashier = get_user_model().objects.create_user(
            username="exchange_test_cashier",
            password="test-only-password",
            role="cashier",
        )

        before = self.counts()

        with self.assertRaises(ExchangePermissionError):
            self.exchange(user=cashier)

        self.assertEqual(before, self.counts())

    def test_invalid_precision_rejected(self):

        before = self.counts()

        with self.assertRaises(ExchangeCalculationError):
            self.exchange(
                base_amount=Decimal("100.001"),
            )

        self.assertEqual(before, self.counts())

    def test_standalone_clearing_rejected(self):

        before = self.counts()

        with self.assertRaises(IntegrityError):
            cash_in(
                user=self.owner,
                reference=uuid4(),
                session_id=self.session.pk,
                register_account_id=self.register_account.pk,
                counterpart_account_id=self.clearing["AFN"].pk,
                amount="100",
                description="Invalid standalone FX clearing",
            )

        self.assertEqual(before, self.counts())

    def test_exchange_is_immutable(self):

        result = self.exchange()

        with self.assertRaises(IntegrityError):
            ExchangeTransaction.objects.filter(
                pk=result.pk,
            ).update(notes="Modified")

        with self.assertRaises(IntegrityError):
            result.delete()

    def test_concurrent_identical_exchange_requests(self):

        from apps.treasury.concurrency_test_utils import run_concurrent

        before = self.counts()
        owner_id = self.owner.pk

        def worker():

            user = get_user_model().objects.get(pk=owner_id)

            return self.exchange(user=user).pk

        first, second = run_concurrent(worker, worker)

        self.assertEqual(first, second)

        self.assertEqual(
            self.counts(),
            (before[0] + 1, before[1] + 2, before[2] + 2),
        )

        self.assertEqual(
            self.balance(self.usd_mapping),
            Decimal("100"),
        )

        self.assertEqual(
            self.balance(self.register_account),
            Decimal("3500"),
        )

    def test_concurrent_exchanges_cannot_overdraw(self):

        from apps.treasury.concurrency_test_utils import run_concurrent

        manager = get_user_model().objects.create_user(
            username="concurrent_exchange_manager",
            password="TestPassword123!",
            role="manager",
        )

        before = self.counts()

        def worker(user_id):

            user = get_user_model().objects.get(pk=user_id)

            try:

                self.exchange(
                    user=user,
                    reference=uuid4(),
                    base_amount=Decimal("100"),
                )

                return "success"

            except InsufficientCashBalanceError:

                return "insufficient_cash"

        results = run_concurrent(
            lambda: worker(self.owner.pk),
            lambda: worker(manager.pk),
        )

        self.assertCountEqual(
            results,
            ["success", "insufficient_cash"],
        )

        self.assertEqual(
            self.counts(),
            (before[0] + 1, before[1] + 2, before[2] + 2),
        )

        self.assertEqual(
            self.balance(self.usd_mapping),
            Decimal("100"),
        )

        self.assertEqual(
            self.balance(self.register_account),
            Decimal("3500"),
        )

