from django.conf import settings
from django.db import models
from django.db.models import Q


class Customer(models.Model):

    code = models.CharField(max_length=12, unique=True)
    name = models.CharField(max_length=150)
    phone = models.CharField(max_length=30, blank=True, default="")
    province = models.CharField(max_length=100, blank=True, default="")
    city = models.CharField(max_length=100, blank=True, default="")
    address = models.TextField(blank=True, default="")
    notes = models.TextField(blank=True, default="")
    is_active = models.BooleanField(default=True, db_index=True)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_customers",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:

        ordering = ["code"]

        constraints = [
            models.CheckConstraint(
                condition=Q(code__regex=r"^[A-Z0-9]{1,12}$"),
                name="customer_valid_code",
            ),
            models.CheckConstraint(
                condition=~Q(name=""),
                name="customer_nonempty_name",
            ),
        ]

    def __str__(self):
        return f"{self.code} - {self.name}"


class CustomerAccount(models.Model):

    customer = models.ForeignKey(
        Customer,
        on_delete=models.PROTECT,
        related_name="accounts",
    )

    currency = models.ForeignKey(
        "currencies.Currency",
        on_delete=models.PROTECT,
        related_name="customer_accounts",
    )

    receivable_account = models.OneToOneField(
        "accounting.Account",
        on_delete=models.PROTECT,
        related_name="customer_receivable",
    )

    payable_account = models.OneToOneField(
        "accounting.Account",
        on_delete=models.PROTECT,
        related_name="customer_payable",
    )

    is_active = models.BooleanField(default=True, db_index=True)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_customer_accounts",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:

        ordering = ["customer_id", "currency_id"]

        constraints = [
            models.UniqueConstraint(
                fields=["customer", "currency"],
                name="customer_unique_currency_account",
            ),
            models.CheckConstraint(
                condition=~Q(
                    receivable_account=models.F("payable_account")
                ),
                name="customer_distinct_ledger_accounts",
            ),
        ]

    def __str__(self):
        return f"{self.customer.code} - {self.currency.code}"


class CustomerTransaction(models.Model):

    class Operation(models.TextChoices):

        DEPOSIT = "deposit", "Deposit"
        WITHDRAWAL = "withdrawal", "Withdrawal"
        LOAN = "loan", "Issue Loan"
        REPAYMENT = "repayment", "Loan Repayment"
        REVERSAL = "reversal", "Transaction Reversal"

    reference = models.UUIDField(unique=True, editable=False)

    customer_account = models.ForeignKey(
        CustomerAccount,
        on_delete=models.PROTECT,
        related_name="transactions",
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

    loan = models.ForeignKey(
        "self",
        on_delete=models.PROTECT,
        related_name="repayments",
        null=True,
        blank=True,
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
        related_name="customer_transactions",
    )

    cash_transaction = models.OneToOneField(
        "treasury.CashTransaction",
        on_delete=models.PROTECT,
        related_name="customer_transaction",
    )

    business_date = models.DateField(db_index=True)

    notes = models.CharField(
        max_length=1000,
        blank=True,
        default="",
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_customer_transactions",
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:

        ordering = ["-business_date", "-id"]

        indexes = [
            models.Index(
                fields=["customer_account", "operation", "business_date"],
                name="customer_tx_account_op_date",
            ),
        ]

        constraints = [
            models.CheckConstraint(
                condition=Q(amount__gt=0),
                name="customer_tx_positive_amount",
            ),
            models.CheckConstraint(
                condition=Q(
                    operation__in=[
                        "deposit",
                        "withdrawal",
                        "loan",
                        "repayment",
                        "reversal",
                    ]
                ),
                name="customer_tx_valid_operation",
            ),
            models.CheckConstraint(
                condition=(
                    Q(operation="repayment", loan__isnull=False)
                    | Q(
                        operation__in=["deposit", "withdrawal", "loan", "reversal"],
                        loan__isnull=True,
                    )
                ),
                name="customer_tx_valid_loan_link",
            ),
            models.CheckConstraint(
                condition=~Q(loan=models.F("id")),
                name="customer_tx_no_self_loan",
            ),
            models.CheckConstraint(
                condition=(
                    Q(
                        operation="reversal",
                        reversal_of__isnull=False,
                    )
                    | (
                        ~Q(operation="reversal")
                        & Q(reversal_of__isnull=True)
                    )
                ),
                name="customer_tx_valid_reversal_link",
            ),
            models.CheckConstraint(
                condition=~Q(reversal_of=models.F("id")),
                name="customer_tx_no_self_reversal",
            ),

        ]

    def __str__(self):
        return f"{self.operation} - {self.amount} - {self.reference}"
