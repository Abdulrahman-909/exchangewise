from decimal import Decimal
from io import StringIO
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TransactionTestCase
from django.utils import timezone

from apps.accounting.models import Account, JournalEntry
from apps.accounting.services.balances import get_account_balance

from apps.currencies.models import Currency

from apps.customers.models import CustomerTransaction
from apps.customers.services.management import create_customer
from apps.customers.services.accounts import create_customer_account
from apps.customers.services.balances import get_customer_account_balance

from apps.customers.services.transactions import (
    record_customer_transaction,
    get_outstanding_loan,
    reverse_customer_transaction,
)

from apps.customers.services.exceptions import (
    CustomerValidationError,
    CustomerConflictError,
    CustomerPermissionError,
    CustomerNotFoundError,
)

from apps.treasury.models import (
    CashRegister,
    CashRegisterAccount,
    CashSession,
    CashCount,
    CashTransaction,
)

from apps.treasury.services.transactions import cash_in


D = Decimal


class CustomerTransactionTests(TransactionTestCase):

    def setUp(self):

        self.owner = get_user_model().objects.create_user(
            username="customer-finance-owner",
            password="test-password",
            role="owner",
        )

        self.currency = Currency.objects.create(
            code="AFN",
            name_en="Afghan Afghani",
            name_fa="AFN",
            decimal_places=2,
            is_active=True,
        )

        call_command(
            "seed_accounts",
            stdout=StringIO(),
        )

        self.customer = create_customer(
            user=self.owner,
            code="CUS0001",
            name="Test Customer",
        )

        self.customer_account = create_customer_account(
            user=self.owner,
            customer_id=self.customer.pk,
            currency_id=self.currency.pk,
        )

        self.cash_account = Account.objects.get(
            code="1100-AFN",
        )

        self.capital = Account.objects.get(
            code="3100-AFN",
        )

        self.register = CashRegister.objects.create(
            code="CUSTOMER-TEST",
            name_en="Customer Test Register",
            name_fa="Customer Test Register",
        )

        self.cash_mapping = CashRegisterAccount.objects.create(
            register=self.register,
            currency=self.currency,
            account=self.cash_account,
        )

        self.session = CashSession.objects.create(
            register=self.register,
            business_date=timezone.localdate(),
            status="open",
            opened_by=self.owner,
        )

        CashCount.objects.create(
            session=self.session,
            register_account=self.cash_mapping,
            count_type="opening",
            expected_amount=D("0"),
            counted_amount=D("0"),
            counted_by=self.owner,
        )

        cash_in(
            user=self.owner,
            reference=uuid4(),
            session_id=self.session.pk,
            register_account_id=self.cash_mapping.pk,
            counterpart_account_id=self.capital.pk,
            amount=D("100000"),
            description="Test capital funding",
        )

    def record(self, operation, amount, **overrides):

        data = {
            "user": self.owner,
            "reference": uuid4(),
            "customer_account_id": self.customer_account.pk,
            "operation": operation,
            "amount": amount,
            "session_id": self.session.pk,
        }

        data.update(overrides)

        return record_customer_transaction(**data)

    def balance(self, account):

        return get_account_balance(
            account_id=account.pk,
        )

    def customer_balance(self):

        return get_customer_account_balance(
            customer_account_id=self.customer_account.pk,
        )

    def counts(self):

        return (
            CustomerTransaction.objects.count(),
            CashTransaction.objects.count(),
            JournalEntry.objects.count(),
        )

    def test_deposit(self):

        result = self.record("deposit", "10000")

        self.assertEqual(result.operation, "deposit")
        self.assertEqual(result.amount, D("10000"))

        self.assertEqual(
            result.cash_transaction.transaction_type,
            "cash_in",
        )

        self.assertEqual(
            self.balance(self.cash_account),
            D("110000"),
        )

        self.assertEqual(
            self.customer_balance()["payable"],
            D("10000"),
        )

        self.assertEqual(
            self.customer_balance()["receivable"],
            D("0"),
        )

        journal = result.cash_transaction.journal_entry

        self.assertEqual(journal.status, "posted")

        self.assertTrue(
            journal.lines.filter(
                account=self.cash_account,
                debit=D("10000"),
                credit=D("0"),
            ).exists()
        )

        self.assertTrue(
            journal.lines.filter(
                account_id=self.customer_account.payable_account_id,
                debit=D("0"),
                credit=D("10000"),
            ).exists()
        )

    def test_withdrawal(self):

        self.record("deposit", "10000")

        result = self.record("withdrawal", "3000")

        self.assertEqual(
            result.cash_transaction.transaction_type,
            "cash_out",
        )

        self.assertEqual(
            self.balance(self.cash_account),
            D("107000"),
        )

        self.assertEqual(
            self.customer_balance()["payable"],
            D("7000"),
        )

    def test_loan_issuance(self):

        loan = self.record("loan", "5000")

        self.assertEqual(
            self.balance(self.cash_account),
            D("95000"),
        )

        self.assertEqual(
            self.customer_balance()["receivable"],
            D("5000"),
        )

        self.assertEqual(
            get_outstanding_loan(loan),
            D("5000"),
        )

    def test_partial_loan_repayment(self):

        loan = self.record("loan", "5000")

        repayment = self.record(
            "repayment",
            "2000",
            loan_id=loan.pk,
        )

        self.assertEqual(repayment.loan_id, loan.pk)

        self.assertEqual(
            get_outstanding_loan(loan),
            D("3000"),
        )

        self.assertEqual(
            self.customer_balance()["receivable"],
            D("3000"),
        )

        self.assertEqual(
            self.balance(self.cash_account),
            D("97000"),
        )

    def test_multiple_independent_loans(self):

        first = self.record("loan", "5000")
        second = self.record("loan", "7000")

        self.record(
            "repayment",
            "5000",
            loan_id=first.pk,
        )

        self.assertEqual(
            get_outstanding_loan(first),
            D("0"),
        )

        self.assertEqual(
            get_outstanding_loan(second),
            D("7000"),
        )

    def test_deposits_and_loans_are_separate(self):

        self.record("deposit", "10000")
        self.record("loan", "5000")

        balance = self.customer_balance()

        self.assertEqual(balance["payable"], D("10000"))
        self.assertEqual(balance["receivable"], D("5000"))
        self.assertEqual(balance["net_balance"], D("-5000"))

    def test_rejects_excessive_withdrawal(self):

        self.record("deposit", "1000")

        before = self.counts()

        with self.assertRaises(CustomerValidationError):

            self.record("withdrawal", "1001")

        self.assertEqual(self.counts(), before)

        self.assertEqual(
            self.customer_balance()["payable"],
            D("1000"),
        )

    def test_rejects_excessive_loan_repayment(self):

        loan = self.record("loan", "1000")

        self.record(
            "repayment",
            "500",
            loan_id=loan.pk,
        )

        before = self.counts()

        with self.assertRaises(CustomerValidationError):

            self.record(
                "repayment",
                "501",
                loan_id=loan.pk,
            )

        self.assertEqual(self.counts(), before)

    def test_rejects_repayment_against_deposit(self):

        deposit = self.record("deposit", "1000")

        before = self.counts()

        with self.assertRaises(CustomerValidationError):

            self.record(
                "repayment",
                "100",
                loan_id=deposit.pk,
            )

        self.assertEqual(self.counts(), before)

    def test_rejects_insufficient_treasury_balance(self):

        before = self.counts()

        with self.assertRaises(CustomerValidationError):

            self.record("loan", "100001")

        self.assertEqual(self.counts(), before)

        self.assertEqual(
            self.balance(self.cash_account),
            D("100000"),
        )

    def test_exact_retry_is_idempotent(self):

        reference = uuid4()

        first = self.record(
            "deposit",
            "1000",
            reference=reference,
        )

        before = self.counts()

        second = self.record(
            "deposit",
            "1000",
            reference=reference,
        )

        self.assertEqual(first.pk, second.pk)
        self.assertEqual(self.counts(), before)

    def test_reference_conflict(self):

        reference = uuid4()

        self.record(
            "deposit",
            "1000",
            reference=reference,
        )

        before = self.counts()

        with self.assertRaises(CustomerConflictError):

            self.record(
                "deposit",
                "2000",
                reference=reference,
            )

        self.assertEqual(self.counts(), before)

    def test_rejects_invalid_amounts(self):

        before = self.counts()

        for amount in (
            "0",
            "-1",
            "NaN",
            "Infinity",
            "10.001",
            10.5,
            True,
        ):

            with self.subTest(amount=amount):

                with self.assertRaises(CustomerValidationError):

                    self.record("deposit", amount)

        self.assertEqual(self.counts(), before)

    def test_rejects_missing_session(self):

        with self.assertRaises(CustomerNotFoundError):

            self.record(
                "deposit",
                "1000",
                session_id=999999999,
            )

    def test_rejects_cashier_operations(self):

        cashier = get_user_model().objects.create_user(
            username="customer-finance-cashier",
            password="test-password",
            role="cashier",
        )

        with self.assertRaises(CustomerPermissionError):

            self.record(
                "deposit",
                "1000",
                user=cashier,
            )

    def test_customer_transaction_is_immutable(self):

        result = self.record("deposit", "1000")

        with self.assertRaises(IntegrityError):

            with transaction.atomic():

                CustomerTransaction.objects.filter(
                    pk=result.pk
                ).update(amount=D("2000"))

        with self.assertRaises(IntegrityError):

            with transaction.atomic():

                CustomerTransaction.objects.filter(
                    pk=result.pk
                ).delete()

        result.refresh_from_db()

        self.assertEqual(result.amount, D("1000"))

    def test_unlinked_treasury_posting_is_blocked(self):

        before = self.counts()

        with self.assertRaisesMessage(
            IntegrityError,
            "Managed customer journal requires exactly one linked customer transaction.",
        ):

            with transaction.atomic():

                cash_in(
                    user=self.owner,
                    reference=uuid4(),
                    session_id=self.session.pk,
                    register_account_id=self.cash_mapping.pk,
                    counterpart_account_id=(
                        self.customer_account.payable_account_id
                    ),
                    amount=D("1000"),
                    description="Unauthorized customer deposit",
                )

        self.assertEqual(self.counts(), before)

    def test_dedicated_ledger_structure_is_protected(self):

        with self.assertRaises(IntegrityError):

            with transaction.atomic():

                Account.objects.filter(
                    pk=self.customer_account.payable_account_id
                ).update(is_postable=False)

        account = Account.objects.get(
            pk=self.customer_account.payable_account_id,
        )

        self.assertTrue(account.is_postable)


    def run_concurrent_operations(self, operations):

        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        from django.db import connections

        barrier = Barrier(len(operations))

        def worker(data):

            try:

                barrier.wait(timeout=15)

                result = record_customer_transaction(**data)

                return ("success", result.pk)

            except CustomerValidationError:

                return ("rejected", None)

            finally:

                connections.close_all()

        with ThreadPoolExecutor(
            max_workers=len(operations),
        ) as executor:

            futures = [
                executor.submit(worker, operation)
                for operation in operations
            ]

            return [
                future.result(timeout=30)
                for future in futures
            ]


    def test_concurrent_withdrawals(self):

        self.record("deposit", "1000")

        manager = get_user_model().objects.create_user(
            username="concurrent-customer-manager",
            password="test-password",
            role="manager",
        )

        operations = [
            {
                "user": user,
                "reference": uuid4(),
                "customer_account_id": self.customer_account.pk,
                "operation": "withdrawal",
                "amount": "800",
                "session_id": self.session.pk,
            }
            for user in (self.owner, manager)
        ]

        results = self.run_concurrent_operations(
            operations
        )

        self.assertCountEqual(
            [result[0] for result in results],
            ["success", "rejected"],
        )

        self.assertEqual(
            self.customer_balance()["payable"],
            D("200"),
        )

        self.assertEqual(
            CustomerTransaction.objects.filter(
                operation="withdrawal",
            ).count(),
            1,
        )


    def test_concurrent_loan_repayments(self):

        loan = self.record("loan", "1000")

        manager = get_user_model().objects.create_user(
            username="concurrent-loan-manager",
            password="test-password",
            role="manager",
        )

        operations = [
            {
                "user": user,
                "reference": uuid4(),
                "customer_account_id": self.customer_account.pk,
                "operation": "repayment",
                "amount": "800",
                "session_id": self.session.pk,
                "loan_id": loan.pk,
            }
            for user in (self.owner, manager)
        ]

        results = self.run_concurrent_operations(
            operations
        )

        self.assertCountEqual(
            [result[0] for result in results],
            ["success", "rejected"],
        )

        self.assertEqual(
            get_outstanding_loan(loan),
            D("200"),
        )


    def test_concurrent_duplicate_reference(self):

        operation = {
            "user": self.owner,
            "reference": uuid4(),
            "customer_account_id": self.customer_account.pk,
            "operation": "deposit",
            "amount": "1000",
            "session_id": self.session.pk,
        }

        results = self.run_concurrent_operations(
            [operation.copy(), operation.copy()]
        )

        self.assertEqual(results[0][0], "success")
        self.assertEqual(results[1][0], "success")

        self.assertEqual(
            results[0][1],
            results[1][1],
        )

        self.assertEqual(
            CustomerTransaction.objects.count(),
            1,
        )

        self.assertEqual(
            self.customer_balance()["payable"],
            D("1000"),
        )


    def reverse(self, original, **overrides):

        data = {
            "user": self.owner,
            "reference": uuid4(),
            "transaction_id": original.pk,
            "session_id": self.session.pk,
            "reason": "Test transaction correction",
        }

        data.update(overrides)

        return reverse_customer_transaction(**data)


    def test_reverse_deposit(self):

        deposit = self.record("deposit", "1000")

        reversal = self.reverse(deposit)

        self.assertEqual(reversal.operation, "reversal")
        self.assertEqual(reversal.reversal_of_id, deposit.pk)
        self.assertEqual(reversal.amount, D("1000"))

        self.assertEqual(
            reversal.cash_transaction.transaction_type,
            "cash_out",
        )

        self.assertEqual(
            self.customer_balance()["payable"],
            D("0"),
        )

        self.assertEqual(
            self.balance(self.cash_account),
            D("100000"),
        )

        deposit.refresh_from_db()

        self.assertEqual(deposit.operation, "deposit")
        self.assertEqual(deposit.amount, D("1000"))

        self.assertEqual(
            deposit.cash_transaction.journal_entry.status,
            "posted",
        )


    def test_reverse_withdrawal(self):

        self.record("deposit", "1000")
        withdrawal = self.record("withdrawal", "400")

        reversal = self.reverse(withdrawal)

        self.assertEqual(
            reversal.cash_transaction.transaction_type,
            "cash_in",
        )

        self.assertEqual(
            self.customer_balance()["payable"],
            D("1000"),
        )

        self.assertEqual(
            self.balance(self.cash_account),
            D("101000"),
        )


    def test_reverse_loan_issuance(self):

        loan = self.record("loan", "5000")

        reversal = self.reverse(loan)

        self.assertEqual(
            reversal.cash_transaction.transaction_type,
            "cash_in",
        )

        self.assertEqual(
            get_outstanding_loan(loan),
            D("0"),
        )

        self.assertEqual(
            self.customer_balance()["receivable"],
            D("0"),
        )

        self.assertEqual(
            self.balance(self.cash_account),
            D("100000"),
        )


    def test_reverse_loan_repayment(self):

        loan = self.record("loan", "5000")

        repayment = self.record(
            "repayment",
            "2000",
            loan_id=loan.pk,
        )

        reversal = self.reverse(repayment)

        self.assertEqual(
            reversal.cash_transaction.transaction_type,
            "cash_out",
        )

        self.assertEqual(
            get_outstanding_loan(loan),
            D("5000"),
        )

        self.assertEqual(
            self.customer_balance()["receivable"],
            D("5000"),
        )

        self.assertEqual(
            self.balance(self.cash_account),
            D("95000"),
        )


    def test_cannot_reverse_loan_with_effective_repayments(self):

        loan = self.record("loan", "5000")

        self.record(
            "repayment",
            "2000",
            loan_id=loan.pk,
        )

        before = self.counts()

        with self.assertRaises(CustomerValidationError):

            self.reverse(loan)

        self.assertEqual(self.counts(), before)


    def test_reverse_loan_after_repayments_are_reversed(self):

        loan = self.record("loan", "5000")

        repayment = self.record(
            "repayment",
            "2000",
            loan_id=loan.pk,
        )

        self.reverse(repayment)
        self.reverse(loan)

        self.assertEqual(
            get_outstanding_loan(loan),
            D("0"),
        )

        self.assertEqual(
            self.customer_balance()["receivable"],
            D("0"),
        )

        self.assertEqual(
            self.balance(self.cash_account),
            D("100000"),
        )


    def test_cannot_repay_reversed_loan(self):

        loan = self.record("loan", "5000")

        self.reverse(loan)

        before = self.counts()

        with self.assertRaises(CustomerValidationError):

            self.record(
                "repayment",
                "1000",
                loan_id=loan.pk,
            )

        self.assertEqual(self.counts(), before)


    def test_reversal_retry_is_idempotent(self):

        deposit = self.record("deposit", "1000")

        reference = uuid4()

        first = self.reverse(
            deposit,
            reference=reference,
        )

        before = self.counts()

        second = self.reverse(
            deposit,
            reference=reference,
        )

        self.assertEqual(first.pk, second.pk)
        self.assertEqual(self.counts(), before)


    def test_duplicate_reversal_is_rejected(self):

        deposit = self.record("deposit", "1000")

        self.reverse(deposit)

        before = self.counts()

        with self.assertRaises(CustomerConflictError):

            self.reverse(deposit)

        self.assertEqual(self.counts(), before)


    def test_cannot_reverse_a_reversal(self):

        deposit = self.record("deposit", "1000")

        reversal = self.reverse(deposit)

        with self.assertRaises(CustomerValidationError):

            self.reverse(reversal)


    def test_reversal_requires_reason(self):

        deposit = self.record("deposit", "1000")

        before = self.counts()

        with self.assertRaises(CustomerValidationError):

            self.reverse(
                deposit,
                reason="   ",
            )

        self.assertEqual(self.counts(), before)


    def test_reversal_respects_deposit_balance(self):

        deposit = self.record("deposit", "1000")

        self.record("withdrawal", "500")

        before = self.counts()

        with self.assertRaises(CustomerValidationError):

            self.reverse(deposit)

        self.assertEqual(self.counts(), before)

        self.assertEqual(
            self.customer_balance()["payable"],
            D("500"),
        )


    def test_reversal_respects_treasury_balance(self):

        deposit = self.record("deposit", "1000")

        self.record("loan", "101000")

        self.assertEqual(
            self.balance(self.cash_account),
            D("0"),
        )

        before = self.counts()

        with self.assertRaises(CustomerValidationError):

            self.reverse(deposit)

        self.assertEqual(self.counts(), before)


    def api_client(self, user=None):

        from rest_framework.test import APIClient

        client = APIClient()

        client.force_authenticate(
            user=user or self.owner,
        )

        return client


    def api_transaction(self, operation, amount, **overrides):

        data = {
            "reference": str(uuid4()),
            "customer_account_id": self.customer_account.pk,
            "operation": operation,
            "amount": amount,
            "session_id": self.session.pk,
        }

        data.update(overrides)

        return self.api_client().post(
            "/api/customers/transactions/",
            data,
            format="json",
        )


    def test_api_create_deposit(self):

        response = self.api_transaction(
            "deposit",
            "1000.00",
        )

        self.assertEqual(
            response.status_code,
            201,
            response.data,
        )

        self.assertEqual(
            response.data["operation"],
            "deposit",
        )

        self.assertEqual(
            D(response.data["amount"]),
            D("1000"),
        )

        self.assertEqual(
            response.data["currency_code"],
            "AFN",
        )

        self.assertEqual(
            response.data["cash_operation"],
            "cash_in",
        )

        self.assertIsNotNone(
            response.data["journal_entry_id"]
        )

        self.assertEqual(
            self.customer_balance()["payable"],
            D("1000"),
        )


    def test_api_transaction_detail(self):

        result = self.record("deposit", "1000")

        response = self.api_client().get(
            f"/api/customers/transactions/{result.pk}/"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["id"], result.pk)
        self.assertEqual(
            response.data["reference"],
            str(result.reference),
        )


    def test_api_transaction_reference_recovery(self):

        first = self.record("deposit", "1000")

        self.record("deposit", "2000")

        response = self.api_client().get(
            "/api/customers/transactions/",
            {"reference": str(first.reference)},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)

        self.assertEqual(
            response.data["results"][0]["id"],
            first.pk,
        )


    def test_api_transaction_retry(self):

        reference = str(uuid4())

        first = self.api_transaction(
            "deposit",
            "1000",
            reference=reference,
        )

        self.assertEqual(first.status_code, 201)

        before = self.counts()

        second = self.api_transaction(
            "deposit",
            "1000",
            reference=reference,
        )

        self.assertEqual(second.status_code, 201)
        self.assertEqual(first.data["id"], second.data["id"])
        self.assertEqual(self.counts(), before)


    def test_api_reference_conflict(self):

        reference = str(uuid4())

        first = self.api_transaction(
            "deposit",
            "1000",
            reference=reference,
        )

        self.assertEqual(first.status_code, 201)

        response = self.api_transaction(
            "deposit",
            "2000",
            reference=reference,
        )

        self.assertEqual(response.status_code, 409)


    def test_api_rejects_numeric_amount(self):

        for amount in (1000, 1000.25, True):

            with self.subTest(amount=amount):

                response = self.api_transaction(
                    "deposit",
                    amount,
                )

                self.assertEqual(
                    response.status_code,
                    400,
                )


    def test_api_rejects_excessive_withdrawal(self):

        self.record("deposit", "1000")

        before = self.counts()

        response = self.api_transaction(
            "withdrawal",
            "1001",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.counts(), before)


    def test_api_repayment_requires_loan(self):

        response = self.api_transaction(
            "repayment",
            "1000",
        )

        self.assertEqual(response.status_code, 400)


    def test_api_outstanding_loan_filter(self):

        first = self.record("loan", "5000")
        second = self.record("loan", "3000")

        self.record(
            "repayment",
            "2000",
            loan_id=first.pk,
        )

        self.record(
            "repayment",
            "3000",
            loan_id=second.pk,
        )

        response = self.api_client().get(
            "/api/customers/transactions/",
            {
                "customer_account_id":
                    self.customer_account.pk,
                "operation": "loan",
                "outstanding_only": "true",
            },
        )

        self.assertEqual(
            response.status_code,
            200,
            response.data,
        )

        self.assertEqual(response.data["count"], 1)

        result = response.data["results"][0]

        self.assertEqual(result["id"], first.pk)

        self.assertEqual(
            D(result["outstanding_amount"]),
            D("3000"),
        )


    def test_api_outstanding_loan_after_repayment_reversal(self):

        loan = self.record("loan", "5000")

        repayment = self.record(
            "repayment",
            "5000",
            loan_id=loan.pk,
        )

        self.reverse(repayment)

        response = self.api_client().get(
            "/api/customers/transactions/",
            {
                "operation": "loan",
                "outstanding_only": "true",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)

        self.assertEqual(
            D(response.data["results"][0]["outstanding_amount"]),
            D("5000"),
        )


    def test_api_reverse_transaction(self):

        deposit = self.record("deposit", "1000")

        response = self.api_client().post(
            f"/api/customers/transactions/{deposit.pk}/reverse/",
            {
                "reference": str(uuid4()),
                "session_id": self.session.pk,
                "reason": "Test correction",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            201,
            response.data,
        )

        self.assertEqual(response.data["operation"], "reversal")
        self.assertEqual(response.data["reversal_of_id"], deposit.pk)

        original = self.api_client().get(
            f"/api/customers/transactions/{deposit.pk}/"
        )

        self.assertEqual(
            original.data["reversal_transaction_id"],
            response.data["id"],
        )


    def test_api_accountant_read_only(self):

        deposit = self.record("deposit", "1000")

        accountant = get_user_model().objects.create_user(
            username="customer-api-accountant",
            password="test-password",
            role="accountant",
        )

        client = self.api_client(accountant)

        response = client.get(
            "/api/customers/transactions/"
        )

        self.assertEqual(response.status_code, 200)

        response = client.post(
            "/api/customers/transactions/",
            {},
            format="json",
        )

        self.assertEqual(response.status_code, 403)

        response = client.post(
            f"/api/customers/transactions/{deposit.pk}/reverse/",
            {},
            format="json",
        )

        self.assertEqual(response.status_code, 403)


    def test_api_cashier_denied(self):

        cashier = get_user_model().objects.create_user(
            username="customer-api-cashier",
            password="test-password",
            role="cashier",
        )

        response = self.api_client(cashier).get(
            "/api/customers/transactions/"
        )

        self.assertEqual(response.status_code, 403)


    def test_api_rejects_direct_reversal_creation(self):

        response = self.api_transaction(
            "reversal",
            "1000",
        )

        self.assertEqual(response.status_code, 400)


    def test_api_rejects_invalid_date_range(self):

        response = self.api_client().get(
            "/api/customers/transactions/",
            {
                "date_from": "2026-12-31",
                "date_to": "2026-12-01",
            },
        )

        self.assertEqual(response.status_code, 400)


    def raw_customer_operation(
        self,
        operation,
        amount,
        *,
        cash_direction,
        counterpart_id,
        loan_id=None,
        reversal_of_id=None,
        recorded_amount=None,
        notes="Database integrity test",
    ):

        from apps.treasury.services.transactions import cash_out

        reference = uuid4()

        cash_service = (
            cash_in if cash_direction == "in" else cash_out
        )

        with transaction.atomic():

            movement = cash_service(
                user=self.owner,
                reference=reference,
                session_id=self.session.pk,
                register_account_id=self.cash_mapping.pk,
                counterpart_account_id=counterpart_id,
                amount=D(amount),
                description="Database integrity test",
            )

            return CustomerTransaction.objects.create(
                reference=reference,
                customer_account=self.customer_account,
                operation=operation,
                amount=D(
                    recorded_amount
                    if recorded_amount is not None
                    else amount
                ),
                loan_id=loan_id,
                reversal_of_id=reversal_of_id,
                session=self.session,
                cash_transaction=movement,
                business_date=self.session.business_date,
                created_by=self.owner,
                notes=notes,
            )


    def test_database_rejects_excessive_withdrawal(self):

        self.record("deposit", "1000")

        before = self.counts()

        with self.assertRaisesMessage(
            IntegrityError,
            "Insufficient customer deposit balance.",
        ):

            self.raw_customer_operation(
                "withdrawal",
                "1500",
                cash_direction="out",
                counterpart_id=(
                    self.customer_account.payable_account_id
                ),
            )

        self.assertEqual(self.counts(), before)


    def test_database_rejects_excessive_repayment(self):

        loan = self.record("loan", "1000")

        before = self.counts()

        with self.assertRaisesMessage(
            IntegrityError,
            "Repayment exceeds outstanding loan balance.",
        ):

            self.raw_customer_operation(
                "repayment",
                "1500",
                cash_direction="in",
                counterpart_id=(
                    self.customer_account.receivable_account_id
                ),
                loan_id=loan.pk,
            )

        self.assertEqual(self.counts(), before)


    def test_database_rejects_mismatched_amount(self):

        before = self.counts()

        with self.assertRaisesMessage(
            IntegrityError,
            "Customer cash movement details do not match.",
        ):

            self.raw_customer_operation(
                "deposit",
                "1000",
                cash_direction="in",
                counterpart_id=(
                    self.customer_account.payable_account_id
                ),
                recorded_amount="500",
            )

        self.assertEqual(self.counts(), before)


    def test_database_rejects_wrong_loan_reference(self):

        deposit = self.record("deposit", "1000")

        before = self.counts()

        with self.assertRaisesMessage(
            IntegrityError,
            "Invalid original customer loan.",
        ):

            self.raw_customer_operation(
                "repayment",
                "500",
                cash_direction="in",
                counterpart_id=(
                    self.customer_account.receivable_account_id
                ),
                loan_id=deposit.pk,
            )

        self.assertEqual(self.counts(), before)


    def test_database_rejects_partial_reversal(self):

        deposit = self.record("deposit", "1000")

        before = self.counts()

        with self.assertRaisesMessage(
            IntegrityError,
            "Invalid original customer transaction.",
        ):

            self.raw_customer_operation(
                "reversal",
                "500",
                cash_direction="out",
                counterpart_id=(
                    self.customer_account.payable_account_id
                ),
                reversal_of_id=deposit.pk,
            )

        self.assertEqual(self.counts(), before)


    def test_database_rejects_loan_reversal_with_repayments(self):

        loan = self.record("loan", "1000")

        self.record(
            "repayment",
            "500",
            loan_id=loan.pk,
        )

        before = self.counts()

        with self.assertRaisesMessage(
            IntegrityError,
            "Reverse existing loan repayments before reversing loan issuance.",
        ):

            self.raw_customer_operation(
                "reversal",
                "1000",
                cash_direction="in",
                counterpart_id=(
                    self.customer_account.receivable_account_id
                ),
                reversal_of_id=loan.pk,
            )

        self.assertEqual(self.counts(), before)


    def test_database_rejects_reversal_without_reason(self):

        deposit = self.record("deposit", "1000")

        before = self.counts()

        with self.assertRaisesMessage(
            IntegrityError,
            "A reversal reason is required.",
        ):

            self.raw_customer_operation(
                "reversal",
                "1000",
                cash_direction="out",
                counterpart_id=(
                    self.customer_account.payable_account_id
                ),
                reversal_of_id=deposit.pk,
                notes="",
            )

        self.assertEqual(self.counts(), before)
