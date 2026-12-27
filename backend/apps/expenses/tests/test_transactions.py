from decimal import Decimal
from unittest.mock import patch
from uuid import uuid4

from django.db import IntegrityError

from apps.accounting.models import Account, JournalEntry
from apps.accounting.services.balances import get_account_balance
from apps.currencies.models import Currency

from apps.expenses.models import (
    IncomeExpenseCategory,
    IncomeExpenseTransaction,
)

from apps.expenses.services.transactions import (
    record_transaction,
    reverse_transaction,
)

from apps.expenses.services.exceptions import (
    ExpenseValidationError,
    ExpenseConflictError,
    ExpensePermissionError,
    ExpenseNotFoundError,
)

from apps.treasury.models import CashTransaction
from apps.treasury.services.counts import record_closing_count

from .test_protection import IncomeExpenseFixture


class IncomeExpenseServiceTests(IncomeExpenseFixture):

    def record(self, **overrides):

        data = {

            "user": self.owner,

            "reference": uuid4(),

            "category_id": self.income_category.pk,

            "currency_id": self.currency.pk,

            "operation": "income",

            "amount": "100.00",

            "session_id": self.session.pk,

            "notes": "Financial service test",
        }

        data.update(overrides)

        return record_transaction(**data)

    def expense(self, **overrides):

        data = {

            "category_id": self.expense_category.pk,

            "operation": "expense",
        }

        data.update(overrides)

        return self.record(**data)

    def reverse(self, original, **overrides):

        data = {

            "user": self.owner,

            "transaction_id": original.pk,

            "reference": uuid4(),

            "session_id": self.session.pk,

            "reason": "Test correction",
        }

        data.update(overrides)

        return reverse_transaction(**data)

    def balance(self, code):

        return get_account_balance(
            account_id=Account.objects.get(code=code).pk,
        )

    def test_record_income(self):

        result = self.record()

        self.assertEqual(result.operation, "income")

        self.assertEqual(result.amount, Decimal("100"))

        self.assertEqual(
            result.cash_transaction.transaction_type,
            "cash_in",
        )

        self.assertEqual(
            self.balance("1100-USD"),
            Decimal("1100"),
        )

        self.assertEqual(
            self.balance("4300-USD"),
            Decimal("100"),
        )

    def test_record_expense(self):

        result = self.expense()

        self.assertEqual(result.operation, "expense")

        self.assertEqual(
            result.cash_transaction.transaction_type,
            "cash_out",
        )

        self.assertEqual(
            self.balance("1100-USD"),
            Decimal("900"),
        )

        self.assertEqual(
            self.balance("5100-USD"),
            Decimal("100"),
        )

    def test_income_journal_is_posted(self):

        result = self.record()

        journal = result.cash_transaction.journal_entry

        self.assertEqual(journal.status, "posted")

        self.assertEqual(journal.source_type, "treasury")

        self.assertEqual(
            journal.source_reference,
            str(result.reference),
        )

        self.assertEqual(
            journal.entry_date,
            result.business_date,
        )

    def test_reverse_income(self):

        original = self.record()

        reversal = self.reverse(original)

        self.assertEqual(reversal.operation, "reversal")

        self.assertEqual(reversal.reversal_of_id, original.pk)

        self.assertEqual(reversal.amount, original.amount)

        self.assertEqual(
            self.balance("1100-USD"),
            Decimal("1000"),
        )

        self.assertEqual(
            self.balance("4300-USD"),
            Decimal("0"),
        )

    def test_reverse_expense(self):

        original = self.expense()

        reversal = self.reverse(original)

        self.assertEqual(reversal.reversal_of_id, original.pk)

        self.assertEqual(
            reversal.cash_transaction.transaction_type,
            "cash_in",
        )

        self.assertEqual(
            self.balance("1100-USD"),
            Decimal("1000"),
        )

        self.assertEqual(
            self.balance("5100-USD"),
            Decimal("0"),
        )

    def test_exact_transaction_retry(self):

        reference = uuid4()

        original = self.record(reference=reference)

        result = self.record(reference=reference)

        self.assertEqual(result.pk, original.pk)

        self.assertEqual(
            IncomeExpenseTransaction.objects.count(),
            1,
        )

        self.assertEqual(
            self.balance("4300-USD"),
            Decimal("100"),
        )

    def test_conflicting_reference_is_rejected(self):

        reference = uuid4()

        self.record(reference=reference)

        with self.assertRaises(ExpenseConflictError):

            self.record(

                reference=reference,

                amount="200",
            )

    def test_exact_reversal_retry(self):

        original = self.record()

        reference = uuid4()

        first = self.reverse(

            original,

            reference=reference,
        )

        second = self.reverse(

            original,

            reference=reference,
        )

        self.assertEqual(first.pk, second.pk)

        self.assertEqual(
            IncomeExpenseTransaction.objects.count(),
            2,
        )

    def test_second_reversal_is_rejected(self):

        original = self.expense()

        self.reverse(original)

        with self.assertRaises(ExpenseConflictError):

            self.reverse(original)

    def test_reversal_of_reversal_is_rejected(self):

        original = self.record()

        reversal = self.reverse(original)

        with self.assertRaises(ExpenseValidationError):

            self.reverse(reversal)

    def test_reversal_requires_reason(self):

        original = self.record()

        with self.assertRaises(ExpenseValidationError):

            self.reverse(original, reason="   ")

    def test_inactive_category_rejects_new_records(self):

        IncomeExpenseCategory.objects.filter(

            pk=self.income_category.pk,

        ).update(is_active=False)

        with self.assertRaises(ExpenseValidationError):

            self.record()

    def test_inactive_category_allows_reversal(self):

        original = self.expense()

        IncomeExpenseCategory.objects.filter(

            pk=self.expense_category.pk,

        ).update(is_active=False)

        result = self.reverse(original)

        self.assertEqual(
            result.reversal_of_id,
            original.pk,
        )

    def test_invalid_amounts_are_rejected(self):

        for amount in (

            "0",

            "-10",

            "NaN",

            "Infinity",

            "invalid",

            "1.001",

            "1000000000000000000",

            True,

            10.5,
        ):

            with self.subTest(amount=amount):

                with self.assertRaises(ExpenseValidationError):

                    self.record(amount=amount)

        self.assertEqual(
            IncomeExpenseTransaction.objects.count(),
            0,
        )

    def test_insufficient_cash_is_rejected(self):

        with self.assertRaises(ExpenseValidationError):

            self.expense(amount="1001")

        self.assertEqual(
            self.balance("1100-USD"),
            Decimal("1000"),
        )

        self.assertEqual(
            IncomeExpenseTransaction.objects.count(),
            0,
        )

    def test_category_operation_mismatch_is_rejected(self):

        with self.assertRaises(ExpenseValidationError):

            self.record(operation="expense")

    def test_unauthorized_user_is_rejected(self):

        with self.assertRaises(ExpensePermissionError):

            self.record(user=self.viewer)

    def test_unknown_category_is_rejected(self):

        with self.assertRaises(ExpenseNotFoundError):

            self.record(category_id=999999)

    def test_currency_without_register_account_is_rejected(self):

        currency = Currency.objects.create(

            code="EUR",

            name_en="Euro",

            name_fa="Euro",

            decimal_places=2,

            is_active=True,
        )

        with self.assertRaises(ExpenseValidationError):

            self.record(currency_id=currency.pk)

    def test_transaction_reference_used_by_treasury_is_rejected(self):

        movement = self.create_movement(

            direction="cash_in",

            account_code="3100-USD",
        )

        with self.assertRaises(ExpenseConflictError):

            self.record(reference=movement.reference)

    def test_cash_operations_blocked_after_closing_count(self):

        record_closing_count(

            user=self.owner,

            session_id=self.session.pk,

            register_account_id=self.mapping.pk,

            counted_amount=Decimal("1000"),
        )

        with self.assertRaises(ExpenseValidationError):

            self.record()

    def test_financial_failure_rolls_back_treasury_and_journal(self):

        cash_count = CashTransaction.objects.count()

        journal_count = JournalEntry.objects.count()

        with patch(

            "apps.expenses.services.transactions.IncomeExpenseTransaction.objects.create",

            side_effect=IntegrityError("Test failure"),

        ):

            with self.assertRaises(IntegrityError):

                self.record()

        self.assertEqual(
            CashTransaction.objects.count(),
            cash_count,
        )

        self.assertEqual(
            JournalEntry.objects.count(),
            journal_count,
        )

        self.assertEqual(
            self.balance("1100-USD"),
            Decimal("1000"),
        )

        self.assertEqual(
            self.balance("4300-USD"),
            Decimal("0"),
        )


from django.contrib.auth import get_user_model
from django.test import TransactionTestCase

from apps.treasury.concurrency_test_utils import run_concurrent
from apps.treasury.services.exceptions import InsufficientCashBalanceError


class IncomeExpenseConcurrencyTests(TransactionTestCase):

    record = IncomeExpenseServiceTests.record
    expense = IncomeExpenseServiceTests.expense
    reverse = IncomeExpenseServiceTests.reverse
    balance = IncomeExpenseServiceTests.balance

    def setUp(self):

        super().setUp()

        IncomeExpenseFixture.setUpTestData.__func__(self)

        self.manager = get_user_model().objects.create_user(
            username="concurrent_expense_manager",
            password="TestPassword123!",
            role="manager",
        )

    def counts(self):

        return (
            IncomeExpenseTransaction.objects.count(),
            CashTransaction.objects.count(),
            JournalEntry.objects.count(),
        )

    def assert_one_transaction_added(self, before):

        self.assertEqual(
            self.counts(),
            tuple(value + 1 for value in before),
        )

    def test_concurrent_identical_expense_requests(self):

        reference = uuid4()
        owner_id = self.owner.pk
        before = self.counts()

        def worker():

            user = get_user_model().objects.get(pk=owner_id)

            return self.expense(
                user=user,
                reference=reference,
            ).pk

        first, second = run_concurrent(worker, worker)

        self.assertEqual(first, second)

        self.assert_one_transaction_added(before)

        self.assertEqual(
            self.balance("1100-USD"),
            Decimal("900"),
        )

        self.assertEqual(
            self.balance("5100-USD"),
            Decimal("100"),
        )

    def test_concurrent_expenses_cannot_overdraw(self):

        before = self.counts()

        def worker(user_id):

            user = get_user_model().objects.get(pk=user_id)

            try:

                self.expense(
                    user=user,
                    amount="700",
                )

                return "success"

            except ExpenseValidationError as exc:

                if not isinstance(
                    exc.__cause__,
                    InsufficientCashBalanceError,
                ):
                    raise

                return "insufficient_cash"

        results = run_concurrent(
            lambda: worker(self.owner.pk),
            lambda: worker(self.manager.pk),
        )

        self.assertCountEqual(
            results,
            ["success", "insufficient_cash"],
        )

        self.assert_one_transaction_added(before)

        self.assertEqual(
            self.balance("1100-USD"),
            Decimal("300"),
        )

        self.assertEqual(
            self.balance("5100-USD"),
            Decimal("700"),
        )

    def test_concurrent_expense_reversals(self):

        original = self.expense()
        before = self.counts()

        def worker(user_id):

            user = get_user_model().objects.get(pk=user_id)

            try:

                self.reverse(
                    original,
                    user=user,
                )

                return "success"

            except ExpenseConflictError:

                return "already_reversed"

        results = run_concurrent(
            lambda: worker(self.owner.pk),
            lambda: worker(self.manager.pk),
        )

        self.assertCountEqual(
            results,
            ["success", "already_reversed"],
        )

        self.assert_one_transaction_added(before)

        self.assertEqual(
            IncomeExpenseTransaction.objects.filter(
                reversal_of_id=original.pk,
            ).count(),
            1,
        )

        self.assertEqual(
            self.balance("1100-USD"),
            Decimal("1000"),
        )

        self.assertEqual(
            self.balance("5100-USD"),
            Decimal("0"),
        )

