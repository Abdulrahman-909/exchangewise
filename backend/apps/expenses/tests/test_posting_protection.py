from decimal import Decimal

from django.db import connection, IntegrityError, transaction

from apps.accounting.models import Account

from apps.accounting.services.posting import post_journal_entry

from apps.accounting.services.balances import get_account_balance

from .test_protection import IncomeExpenseFixture


class IncomePostingProtectionTests(IncomeExpenseFixture):

    def check_deferred_constraint(self):

        with connection.cursor() as cursor:

            cursor.execute(
                "SET CONSTRAINTS expenses_managed_income_journal IMMEDIATE"
            )

            cursor.execute(
                "SET CONSTRAINTS expenses_managed_income_journal DEFERRED"
            )

    def test_direct_treasury_income_posting_is_rejected(self):

        with self.assertRaisesMessage(
            IntegrityError,
            "Other income accounts require an authorized income transaction.",
        ):

            with transaction.atomic():

                self.create_movement(

                    direction="cash_in",

                    account_code="4300-USD",
                )

                self.check_deferred_constraint()

        self.assertEqual(

            get_account_balance(
                account_id=Account.objects.get(code="4300-USD").pk
            ),

            Decimal("0"),
        )

    def test_direct_accounting_income_posting_is_rejected(self):

        capital = Account.objects.get(code="3100-USD")

        income = Account.objects.get(code="4300-USD")

        with self.assertRaisesMessage(
            IntegrityError,
            "Other income accounts require an authorized income transaction.",
        ):

            with transaction.atomic():

                post_journal_entry(

                    user=self.owner,

                    description="Unauthorized income posting",

                    lines=[

                        {
                            "account_id": capital.pk,
                            "debit": Decimal("50"),
                        },

                        {
                            "account_id": income.pk,
                            "credit": Decimal("50"),
                        },
                    ],
                )

                self.check_deferred_constraint()

    def test_linked_income_transaction_is_accepted(self):

        result = self.create_income()

        self.check_deferred_constraint()

        self.assertEqual(result.operation, "income")

        self.assertEqual(
            result.cash_transaction.journal_entry.status,
            "posted",
        )

    def test_linked_income_reversal_is_accepted(self):

        original = self.create_income()

        movement = self.create_movement(

            direction="cash_out",

            account_code="4300-USD",
        )

        result = self.create_record(

            movement,

            self.income_category,

            operation="reversal",

            reversal_of=original,

            notes="Test correction",
        )

        self.check_deferred_constraint()

        self.assertEqual(
            result.reversal_of_id,
            original.pk,
        )

    def test_existing_generic_expense_posting_remains_supported(self):

        movement = self.create_movement(

            direction="cash_out",

            account_code="5100-USD",
        )

        self.check_deferred_constraint()

        self.assertEqual(
            movement.amount,
            Decimal("100"),
        )

        self.assertEqual(
            movement.journal_entry.status,
            "posted",
        )
