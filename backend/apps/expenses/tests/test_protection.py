from decimal import Decimal
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.utils import timezone

from apps.accounting.models import Account
from apps.currencies.models import Currency

from apps.expenses.models import (
    IncomeExpenseCategory,
    IncomeExpenseTransaction,
)

from apps.treasury.services.registers import create_cash_register
from apps.treasury.services.register_accounts import create_register_account
from apps.treasury.services.sessions import open_cash_session
from apps.treasury.services.counts import record_opening_count
from apps.treasury.services.transactions import cash_in, cash_out


class IncomeExpenseFixture(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.owner = get_user_model().objects.create_user(

            username="m09_owner",

            password="TestPassword123!",

            role="owner",
        )

        cls.viewer = get_user_model().objects.create_user(

            username="m09_viewer",

            password="TestPassword123!",

            role="viewer",
        )

        cls.currency = Currency.objects.create(

            code="USD",

            name_en="US Dollar",

            name_fa="USD",

            decimal_places=2,

            is_active=True,
        )

        call_command("seed_accounts")

        cls.income_category = IncomeExpenseCategory.objects.create(

            code="OTHER",

            name_en="Other Income",

            kind="income",

            created_by=cls.owner,
        )

        cls.expense_category = IncomeExpenseCategory.objects.create(

            code="RENT",

            name_en="Office Rent",

            kind="expense",

            created_by=cls.owner,
        )

        cls.register = create_cash_register(

            user=cls.owner,

            code="M09-TEST",

            name_en="Expense Test Register",

            name_fa="Test Register",
        )

        cls.mapping = create_register_account(

            user=cls.owner,

            register_id=cls.register.pk,

            currency_id=cls.currency.pk,

            account_id=Account.objects.get(code="1100-USD").pk,
        )

        cls.session = open_cash_session(

            user=cls.owner,

            register_id=cls.register.pk,
        )

        record_opening_count(

            user=cls.owner,

            session_id=cls.session.pk,

            register_account_id=cls.mapping.pk,

            counted_amount=Decimal("0"),
        )

        cash_in(

            user=cls.owner,

            session_id=cls.session.pk,

            register_account_id=cls.mapping.pk,

            counterpart_account_id=Account.objects.get(
                code="3100-USD"
            ).pk,

            amount=Decimal("1000"),

            description="Test capital",

            reference=uuid4(),
        )

    def create_movement(
        self,
        *,
        direction,
        account_code,
        amount="100",
    ):

        service = cash_in if direction == "cash_in" else cash_out

        return service(

            user=self.owner,

            session_id=self.session.pk,

            register_account_id=self.mapping.pk,

            counterpart_account_id=Account.objects.get(
                code=account_code
            ).pk,

            amount=Decimal(amount),

            description="Income expense protection test",

            reference=uuid4(),
        )

    def create_record(
        self,
        movement,
        category,
        **overrides,
    ):

        data = {

            "reference": movement.reference,

            "category": category,

            "currency": self.currency,

            "operation": category.kind,

            "amount": movement.amount,

            "session": self.session,

            "cash_transaction": movement,

            "business_date": timezone.localdate(),

            "created_by": self.owner,
        }

        data.update(overrides)

        return IncomeExpenseTransaction.objects.create(**data)

    def create_income(self):

        movement = self.create_movement(

            direction="cash_in",

            account_code="4300-USD",
        )

        return self.create_record(
            movement,
            self.income_category,
        )

    def create_expense(self):

        movement = self.create_movement(

            direction="cash_out",

            account_code="5100-USD",
        )

        return self.create_record(
            movement,
            self.expense_category,
        )

    def assert_rejected(self, action):

        with self.assertRaises(IntegrityError):

            with transaction.atomic():

                action()

class IncomeExpenseProtectionTests(IncomeExpenseFixture):

    def test_valid_income_record(self):

        result = self.create_income()

        self.assertEqual(result.operation, "income")

        self.assertEqual(result.amount, Decimal("100"))

    def test_valid_expense_record(self):

        result = self.create_expense()

        self.assertEqual(result.operation, "expense")

        self.assertEqual(result.amount, Decimal("100"))

    def test_category_kind_is_immutable(self):

        self.assert_rejected(

            lambda: IncomeExpenseCategory.objects.filter(
                pk=self.income_category.pk
            ).update(kind="expense")
        )

    def test_category_code_is_immutable(self):

        self.assert_rejected(

            lambda: IncomeExpenseCategory.objects.filter(
                pk=self.expense_category.pk
            ).update(code="RENT2")
        )

    def test_category_cannot_be_deleted(self):

        self.assert_rejected(

            lambda: IncomeExpenseCategory.objects.filter(
                pk=self.expense_category.pk
            ).delete()
        )

    def test_category_can_be_renamed_and_deactivated(self):

        IncomeExpenseCategory.objects.filter(
            pk=self.expense_category.pk,
        ).update(

            name_en="Updated Office Rent",

            is_active=False,
        )

        self.expense_category.refresh_from_db()

        self.assertEqual(
            self.expense_category.name_en,
            "Updated Office Rent",
        )

        self.assertFalse(self.expense_category.is_active)

    def test_viewer_cannot_create_category(self):

        self.assert_rejected(

            lambda: IncomeExpenseCategory.objects.create(

                code="VIEWER",

                name_en="Unauthorized Category",

                kind="expense",

                created_by=self.viewer,
            )
        )

    def test_wrong_amount_is_rejected(self):

        def attempt():

            movement = self.create_movement(

                direction="cash_in",

                account_code="4300-USD",
            )

            self.create_record(

                movement,

                self.income_category,

                amount=Decimal("99"),
            )

        self.assert_rejected(attempt)

    def test_wrong_reference_is_rejected(self):

        def attempt():

            movement = self.create_movement(

                direction="cash_in",

                account_code="4300-USD",
            )

            self.create_record(

                movement,

                self.income_category,

                reference=uuid4(),
            )

        self.assert_rejected(attempt)

    def test_wrong_ledger_account_is_rejected(self):

        def attempt():

            movement = self.create_movement(

                direction="cash_in",

                account_code="3100-USD",
            )

            self.create_record(
                movement,
                self.income_category,
            )

        self.assert_rejected(attempt)

    def test_operation_category_mismatch_is_rejected(self):

        def attempt():

            movement = self.create_movement(

                direction="cash_in",

                account_code="4300-USD",
            )

            self.create_record(

                movement,

                self.income_category,

                operation="expense",
            )

        self.assert_rejected(attempt)

    def test_inactive_category_rejects_new_transactions(self):

        IncomeExpenseCategory.objects.filter(
            pk=self.income_category.pk,
        ).update(is_active=False)

        self.assert_rejected(self.create_income)

    def test_transaction_is_immutable(self):

        result = self.create_income()

        self.assert_rejected(

            lambda: IncomeExpenseTransaction.objects.filter(
                pk=result.pk,
            ).update(notes="Changed")
        )

    def test_transaction_cannot_be_deleted(self):

        result = self.create_expense()

        self.assert_rejected(

            lambda: IncomeExpenseTransaction.objects.filter(
                pk=result.pk,
            ).delete()
        )

    def test_income_reversal(self):

        original = self.create_income()

        movement = self.create_movement(

            direction="cash_out",

            account_code="4300-USD",
        )

        reversal = self.create_record(

            movement,

            self.income_category,

            operation="reversal",

            reversal_of=original,

            notes="Income correction",
        )

        self.assertEqual(reversal.reversal_of_id, original.pk)

        self.assertEqual(reversal.amount, original.amount)

        original.refresh_from_db()

        self.assertEqual(original.operation, "income")

    def test_expense_reversal_after_category_deactivation(self):

        original = self.create_expense()

        IncomeExpenseCategory.objects.filter(
            pk=self.expense_category.pk,
        ).update(is_active=False)

        movement = self.create_movement(

            direction="cash_in",

            account_code="5100-USD",
        )

        reversal = self.create_record(

            movement,

            self.expense_category,

            operation="reversal",

            reversal_of=original,

            notes="Expense correction",
        )

        self.assertEqual(reversal.reversal_of_id, original.pk)

    def test_partial_reversal_is_rejected(self):

        original = self.create_expense()

        def attempt():

            movement = self.create_movement(

                direction="cash_in",

                account_code="5100-USD",

                amount="50",
            )

            self.create_record(

                movement,

                self.expense_category,

                operation="reversal",

                reversal_of=original,

                notes="Invalid partial reversal",
            )

        self.assert_rejected(attempt)

    def test_duplicate_reversal_is_rejected(self):

        original = self.create_income()

        def reverse():

            movement = self.create_movement(

                direction="cash_out",

                account_code="4300-USD",
            )

            return self.create_record(

                movement,

                self.income_category,

                operation="reversal",

                reversal_of=original,

                notes="Income correction",
            )

        reverse()

        self.assert_rejected(reverse)

    def test_blank_reversal_reason_is_rejected(self):

        original = self.create_expense()

        def attempt():

            movement = self.create_movement(

                direction="cash_in",

                account_code="5100-USD",
            )

            self.create_record(

                movement,

                self.expense_category,

                operation="reversal",

                reversal_of=original,

                notes="   ",
            )

        self.assert_rejected(attempt)
