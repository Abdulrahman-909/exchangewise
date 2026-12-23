from decimal import Decimal

from django.conf import settings
from django.db import models
from django.db.models import Q


class IncomeExpenseCategory(models.Model):

    class Kind(models.TextChoices):

        INCOME = "income", "Income"

        EXPENSE = "expense", "Expense"

    code = models.CharField(
        max_length=20,
        unique=True,
    )

    name_en = models.CharField(
        max_length=150,
    )

    name_fa = models.CharField(
        max_length=150,
        blank=True,
        default="",
    )

    kind = models.CharField(
        max_length=10,
        choices=Kind.choices,
        db_index=True,
    )

    description = models.CharField(
        max_length=1000,
        blank=True,
        default="",
    )

    is_active = models.BooleanField(
        default=True,
        db_index=True,
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_income_expense_categories",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:

        ordering = ["kind", "code"]

        constraints = [

            models.CheckConstraint(

                condition=Q(
                    code__regex=r"^[A-Z0-9][A-Z0-9_-]{0,19}$",
                ),

                name="expense_category_valid_code",
            ),

            models.CheckConstraint(

                condition=~Q(name_en=""),

                name="expense_category_nonempty_name",
            ),

            models.CheckConstraint(

                condition=Q(
                    kind__in=["income", "expense"],
                ),

                name="expense_category_valid_kind",
            ),
        ]

    def __str__(self):

        return f"{self.code} - {self.name_en}"


class IncomeExpenseTransaction(models.Model):

    class Operation(models.TextChoices):

        INCOME = "income", "Income"

        EXPENSE = "expense", "Expense"

        REVERSAL = "reversal", "Reversal"

    reference = models.UUIDField(
        unique=True,
        editable=False,
    )

    category = models.ForeignKey(
        IncomeExpenseCategory,
        on_delete=models.PROTECT,
        related_name="transactions",
    )

    currency = models.ForeignKey(
        "currencies.Currency",
        on_delete=models.PROTECT,
        related_name="income_expense_transactions",
    )

    operation = models.CharField(
        max_length=20,
        choices=Operation.choices,
        db_index=True,
    )

    amount = models.DecimalField(
        max_digits=24,
        decimal_places=6,
    )

    reversal_of = models.OneToOneField(
        "self",
        on_delete=models.PROTECT,
        related_name="reversal",
        null=True,
        blank=True,
    )

    session = models.ForeignKey(
        "treasury.CashSession",
        on_delete=models.PROTECT,
        related_name="income_expense_transactions",
    )

    cash_transaction = models.OneToOneField(
        "treasury.CashTransaction",
        on_delete=models.PROTECT,
        related_name="income_expense_transaction",
    )

    business_date = models.DateField(
        db_index=True,
    )

    external_reference = models.CharField(
        max_length=100,
        blank=True,
        default="",
    )

    notes = models.CharField(
        max_length=1000,
        blank=True,
        default="",
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_income_expense_transactions",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    class Meta:

        ordering = ["-business_date", "-id"]

        indexes = [

            models.Index(
                fields=["category", "business_date"],
                name="expense_tx_category_date",
            ),

            models.Index(
                fields=["currency", "operation", "business_date"],
                name="expense_tx_currency_op_date",
            ),
        ]

        constraints = [

            models.CheckConstraint(

                condition=Q(
                    amount__gt=0,
                    amount__lt=Decimal("1000000000000000000"),
                ),

                name="expense_tx_valid_amount",
            ),

            models.CheckConstraint(

                condition=Q(
                    operation__in=[
                        "income",
                        "expense",
                        "reversal",
                    ],
                ),

                name="expense_tx_valid_operation",
            ),

            models.CheckConstraint(

                condition=(
                    Q(
                        operation="reversal",
                        reversal_of__isnull=False,
                    )
                    |
                    Q(
                        operation__in=["income", "expense"],
                        reversal_of__isnull=True,
                    )
                ),

                name="expense_tx_valid_reversal_link",
            ),

            models.CheckConstraint(

                condition=~Q(
                    reversal_of=models.F("id"),
                ),

                name="expense_tx_no_self_reversal",
            ),

            models.CheckConstraint(

                condition=(
                    ~Q(operation="reversal")
                    |
                    ~Q(notes="")
                ),

                name="expense_tx_reversal_reason",
            ),
        ]

    def __str__(self):

        return (
            f"{self.operation} - "
            f"{self.amount} - "
            f"{self.reference}"
        )
