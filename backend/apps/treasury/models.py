import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q, F
from django.utils import timezone
from apps.accounting.services.validators import validate_amount
from apps.accounting.services.exceptions import AccountingError



class CashRegister(models.Model):

    code = models.CharField(
        max_length=30,
        unique=True,
    )

    name_en = models.CharField(max_length=150)

    name_fa = models.CharField(max_length=150)

    description = models.TextField(
        blank=True,
        default="",
    )

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["code"]

    def __str__(self):
        return f"{self.code} - {self.name_en}"


class CashRegisterAccount(models.Model):

    register = models.ForeignKey(
        CashRegister,
        on_delete=models.PROTECT,
        related_name="currency_accounts",
    )

    currency = models.ForeignKey(
        "currencies.Currency",
        on_delete=models.PROTECT,
        related_name="cash_register_accounts",
    )

    account = models.OneToOneField(
        "accounting.Account",
        on_delete=models.PROTECT,
        related_name="cash_register_account",
    )

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["register_id", "currency_id"]

        constraints = [
            models.UniqueConstraint(
                fields=["register", "currency"],
                name="treasury_unique_register_currency",
            ),
        ]

    def clean(self):
        super().clean()

        errors = {}

        if self.account_id:
            account = self.account

            if account.account_type != "asset":
                errors["account"] = (
                    "A cash register account must be an asset account."
                )

            elif not account.is_postable:
                errors["account"] = (
                    "A cash register account must be postable."
                )

            elif account.currency_id != self.currency_id:
                errors["account"] = (
                    "Accounting account currency must match "
                    "the cash register currency."
                )

            elif self.is_active and not account.is_active:
                errors["account"] = (
                    "The accounting account must be active."
                )

        if self.is_active:

            if self.register_id and not self.register.is_active:
                errors["register"] = (
                    "The cash register must be active."
                )

            if self.currency_id and not self.currency.is_active:
                errors["currency"] = (
                    "The currency must be active."
                )

        if errors:
            raise ValidationError(errors)

    def __str__(self):
        return f"{self.register.code} - {self.currency.code}"


class CashSession(models.Model):

    class Status(models.TextChoices):
        OPEN = "open", "Open"
        CLOSED = "closed", "Closed"

    register = models.ForeignKey(
        CashRegister,
        on_delete=models.PROTECT,
        related_name="sessions",
    )

    business_date = models.DateField(db_index=True)

    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.OPEN,
        db_index=True,
    )

    opened_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="opened_cash_sessions",
    )

    opened_at = models.DateTimeField(auto_now_add=True)

    closed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="closed_cash_sessions",
        null=True,
        blank=True,
    )

    closed_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    has_discrepancy = models.BooleanField(
        default=False,
    )

    discrepancy_reason = models.TextField(
        blank=True,
        default="",
        max_length=1000,
    )

    discrepancy_approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="approved_cash_session_discrepancies",
        null=True,
        blank=True,
    )

    discrepancy_approved_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    notes = models.TextField(
        blank=True,
        default="",
    )

    class Meta:
        ordering = ["-business_date", "-id"]

        constraints = [
            models.UniqueConstraint(
                fields=["register"],
                condition=Q(status="open"),
                name="treasury_one_open_session",
            ),

            models.UniqueConstraint(
                fields=["register", "business_date"],
                name="treasury_unique_daily_session",
            ),

            models.CheckConstraint(
                condition=(
                    Q(
                        status="open",
                        closed_by__isnull=True,
                        closed_at__isnull=True,
                    )
                    |
                    Q(
                        status="closed",
                        closed_by__isnull=False,
                        closed_at__isnull=False,
                    )
                ),
                name="treasury_valid_session_status",
            ),

            models.CheckConstraint(
                condition=(
                    Q(closed_at__isnull=True)
                    | Q(closed_at__gte=F("opened_at"))
                ),
                name="treasury_valid_session_times",
            ),


            models.CheckConstraint(
                condition=(
                    Q(
                        has_discrepancy=False,
                        discrepancy_reason="",
                        discrepancy_approved_by__isnull=True,
                        discrepancy_approved_at__isnull=True,
                    )
                    |
                    (
                        Q(
                            status="closed",
                            has_discrepancy=True,
                            discrepancy_approved_by__isnull=False,
                            discrepancy_approved_at__isnull=False,
                        )
                        & ~Q(discrepancy_reason="")
                    )
                ),
                name="treasury_valid_discrepancy_metadata",
            ),

            models.CheckConstraint(
                condition=(
                    Q(has_discrepancy=False)
                    |
                    Q(
                        discrepancy_approved_by=F("closed_by"),
                    )
                ),
                name="treasury_valid_discrepancy_approver",
            ),

            models.CheckConstraint(
                condition=(
                    Q(discrepancy_approved_at__isnull=True)
                    |
                    Q(
                        discrepancy_approved_at__gte=F("opened_at"),
                        discrepancy_approved_at__lte=F("closed_at"),
                    )
                ),
                name="treasury_valid_discrepancy_times",
            ),
        ]

    def clean(self):
        super().clean()

        errors = {}

        if self.business_date:
            if self.business_date > timezone.localdate():
                errors["business_date"] = (
                    "Business date cannot be in the future."
                )

        if self.status == self.Status.OPEN:
            if self.register_id and not self.register.is_active:
                errors["register"] = (
                    "Cannot open an inactive cash register."
                )

        if errors:
            raise ValidationError(errors)

    def __str__(self):
        return (
            f"{self.register.code} - "
            f"{self.business_date} - {self.status}"
        )


class CashTransaction(models.Model):

    class TransactionType(models.TextChoices):
        CASH_IN = "cash_in", "Cash In"
        CASH_OUT = "cash_out", "Cash Out"
        TRANSFER = "transfer", "Cash Transfer"

    reference = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        editable=False,
    )

    transaction_type = models.CharField(
        max_length=20,
        choices=TransactionType.choices,
        db_index=True,
    )

    source_account = models.ForeignKey(
        CashRegisterAccount,
        on_delete=models.PROTECT,
        related_name="outgoing_transactions",
        null=True,
        blank=True,
    )

    destination_account = models.ForeignKey(
        CashRegisterAccount,
        on_delete=models.PROTECT,
        related_name="incoming_transactions",
        null=True,
        blank=True,
    )

    source_session = models.ForeignKey(
        CashSession,
        on_delete=models.PROTECT,
        related_name="outgoing_transactions",
        null=True,
        blank=True,
    )

    destination_session = models.ForeignKey(
        CashSession,
        on_delete=models.PROTECT,
        related_name="incoming_transactions",
        null=True,
        blank=True,
    )

    currency = models.ForeignKey(
        "currencies.Currency",
        on_delete=models.PROTECT,
        related_name="cash_transactions",
    )

    amount = models.DecimalField(
        max_digits=24,
        decimal_places=6,
    )

    transaction_date = models.DateField(db_index=True)

    description = models.CharField(max_length=1000)

    journal_entry = models.OneToOneField(
        "accounting.JournalEntry",
        on_delete=models.PROTECT,
        related_name="cash_transaction",
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_cash_transactions",
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-transaction_date", "-id"]

        constraints = [
            models.CheckConstraint(
                condition=Q(amount__gt=0),
                name="treasury_positive_amount",
            ),

            models.CheckConstraint(
                condition=(
                    Q(
                        transaction_type="cash_in",
                        source_account__isnull=True,
                        source_session__isnull=True,
                        destination_account__isnull=False,
                        destination_session__isnull=False,
                    )
                    |
                    Q(
                        transaction_type="cash_out",
                        source_account__isnull=False,
                        source_session__isnull=False,
                        destination_account__isnull=True,
                        destination_session__isnull=True,
                    )
                    |
                    Q(
                        transaction_type="transfer",
                        source_account__isnull=False,
                        source_session__isnull=False,
                        destination_account__isnull=False,
                        destination_session__isnull=False,
                    )
                ),
                name="treasury_valid_transaction_sides",
            ),

            models.CheckConstraint(
                condition=(
                    Q(source_account__isnull=True)
                    | Q(destination_account__isnull=True)
                    | ~Q(source_account=F("destination_account"))
                ),
                name="treasury_distinct_transfer_accounts",
            ),
        ]

    def clean(self):
        super().clean()

        errors = {}

        if self.transaction_date:
            if self.transaction_date > timezone.localdate():
                errors["transaction_date"] = (
                    "Transaction date cannot be in the future."
                )

        if self.currency_id and self.amount is not None:
            try:
                amount = validate_amount(
                    self.amount,
                    self.currency,
                    require_active=False,
                )

                if amount <= 0:
                    errors["amount"] = (
                        "Amount must be positive."
                    )

            except AccountingError as exc:
                errors["amount"] = str(exc)

        for side in ("source", "destination"):

            account = getattr(self, f"{side}_account")
            session = getattr(self, f"{side}_session")

            if account is not None:

                if account.currency_id != self.currency_id:
                    errors[f"{side}_account"] = (
                        "Cash account currency does not match."
                    )

            if account is not None and session is not None:

                if account.register_id != session.register_id:
                    errors[f"{side}_session"] = (
                        "Session belongs to a different register."
                    )

                elif session.business_date != self.transaction_date:
                    errors[f"{side}_session"] = (
                        "Session date does not match transaction date."
                    )

        if self.journal_entry_id:

            journal = self.journal_entry

            if journal.source_type != "treasury":
                errors["journal_entry"] = (
                    "A treasury journal entry is required."
                )

            elif journal.status not in ("posted", "reversed"):
                errors["journal_entry"] = (
                    "Journal entry must be finalized."
                )

            elif journal.entry_date != self.transaction_date:
                errors["journal_entry"] = (
                    "Journal date does not match transaction date."
                )

            elif journal.created_by_id != self.created_by_id:
                errors["journal_entry"] = (
                    "Journal creator does not match transaction creator."
                )

        if errors:
            raise ValidationError(errors)

    def __str__(self):
        return (
            f"{self.reference} - "
            f"{self.transaction_type} - "
            f"{self.amount} {self.currency.code}"
        )


class CashCount(models.Model):

    class CountType(models.TextChoices):
        OPENING = "opening", "Opening Count"
        CLOSING = "closing", "Closing Count"

    session = models.ForeignKey(
        CashSession,
        on_delete=models.PROTECT,
        related_name="cash_counts",
    )

    register_account = models.ForeignKey(
        CashRegisterAccount,
        on_delete=models.PROTECT,
        related_name="cash_counts",
    )

    count_type = models.CharField(
        max_length=10,
        choices=CountType.choices,
    )

    expected_amount = models.DecimalField(
        max_digits=50,
        decimal_places=6,
    )

    counted_amount = models.DecimalField(
        max_digits=50,
        decimal_places=6,
    )

    counted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="performed_cash_counts",
    )

    counted_at = models.DateTimeField(auto_now_add=True)

    notes = models.TextField(
        blank=True,
        default="",
    )

    class Meta:
        ordering = ["-counted_at", "-id"]

        constraints = [
            models.UniqueConstraint(
                fields=[
                    "session",
                    "register_account",
                    "count_type",
                ],
                name="treasury_unique_cash_count",
            ),

            models.CheckConstraint(
                condition=Q(counted_amount__gte=0),
                name="treasury_nonnegative_cash_count",
            ),

            models.CheckConstraint(
                condition=Q(
                    count_type__in=["opening", "closing"],
                ),
                name="treasury_valid_count_type",
            ),
        ]

    @property
    def difference(self):
        from decimal import localcontext

        with localcontext() as context:
            context.prec = 52

            return self.counted_amount - self.expected_amount

    def clean(self):
        super().clean()

        errors = {}

        if self.session_id and self.register_account_id:

            if (
                self.session.register_id
                != self.register_account.register_id
            ):
                errors["register_account"] = (
                    "Cash account belongs to a different register."
                )

        if self.register_account_id:

            currency = self.register_account.currency

            for field in ("expected_amount", "counted_amount"):

                amount = getattr(self, field)

                if amount is None:
                    continue

                if not amount.is_finite():
                    errors[field] = (
                        "Amount must be finite."
                    )
                    continue

                if field == "counted_amount" and amount < 0:
                    errors[field] = (
                        "Counted amount cannot be negative."
                    )
                    continue

                from decimal import Decimal, localcontext

                with localcontext() as context:

                    context.prec = 60

                    quantum = Decimal("1").scaleb(
                        -currency.decimal_places
                    )

                    if amount.quantize(quantum) != amount:
                        errors[field] = (
                            "Amount exceeds currency precision."
                        )

        if errors:
            raise ValidationError(errors)

    def __str__(self):
        return (
            f"{self.session_id} - "
            f"{self.register_account.currency.code} - "
            f"{self.count_type}"
        )


class HistoricalSessionRecovery(models.Model):

    session = models.OneToOneField(
        CashSession,
        on_delete=models.PROTECT,
        related_name="historical_recovery",
    )

    recovered_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="recovered_cash_sessions",
    )

    reason = models.TextField(
        max_length=1000,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    class Meta:
        ordering = ["-created_at", "-pk"]

    def __str__(self):
        return f"Historical recovery - Session #{self.session_id}"
