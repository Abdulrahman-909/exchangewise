from django.db import models
from django.db.models import Q


class Account(models.Model):

    class AccountType(models.TextChoices):
        ASSET = "asset", "Asset"
        LIABILITY = "liability", "Liability"
        EQUITY = "equity", "Equity"
        REVENUE = "revenue", "Revenue"
        EXPENSE = "expense", "Expense"

    code = models.CharField(
        max_length=30,
        unique=True,
    )

    name_en = models.CharField(
        max_length=150,
    )

    name_fa = models.CharField(
        max_length=150,
    )

    account_type = models.CharField(
        max_length=20,
        choices=AccountType.choices,
        db_index=True,
    )

    currency = models.ForeignKey(
        "currencies.Currency",
        on_delete=models.PROTECT,
        related_name="accounting_accounts",
        null=True,
        blank=True,
    )

    parent = models.ForeignKey(
        "self",
        on_delete=models.PROTECT,
        related_name="children",
        null=True,
        blank=True,
    )

    is_postable = models.BooleanField(
        default=False,
    )

    is_system = models.BooleanField(
        default=False,
    )

    is_active = models.BooleanField(
        default=True,
        db_index=True,
    )

    description = models.TextField(
        blank=True,
        default="",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:

        ordering = ["code"]

        verbose_name = "Account"

        verbose_name_plural = "Accounts"

        constraints = [
            models.CheckConstraint(
                condition=Q(
                    account_type__in=[
                        "asset",
                        "liability",
                        "equity",
                        "revenue",
                        "expense",
                    ]
                ),
                name="account_valid_type",
            ),

            models.CheckConstraint(
                condition=(
                    Q(is_postable=False)
                    | Q(currency__isnull=False)
                ),
                name="account_postable_requires_currency",
            ),

            models.CheckConstraint(
                condition=~Q(
                    parent=models.F("id")
                ),
                name="account_cannot_be_own_parent",
            ),
        ]

    @property
    def normal_balance(self):

        if self.account_type in (
            self.AccountType.ASSET,
            self.AccountType.EXPENSE,
        ):
            return "debit"

        return "credit"

    def __str__(self):
        return f"{self.code} - {self.name_en}"


class JournalEntry(models.Model):

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        POSTED = "posted", "Posted"
        REVERSED = "reversed", "Reversed"

    class SourceType(models.TextChoices):
        MANUAL = "manual", "Manual Entry"
        OPENING = "opening", "Opening Balance"
        EXCHANGE = "exchange", "Currency Exchange"
        REMITTANCE = "remittance", "Remittance"
        TREASURY = "treasury", "Treasury"
        CUSTOMER = "customer", "Customer Account"
        PARTNER = "partner", "Partner Account"
        EXPENSE = "expense", "Expense"
        SETTLEMENT = "settlement", "Settlement"
        REVERSAL = "reversal", "Reversal"

    entry_number = models.CharField(
        max_length=40,
        unique=True,
    )

    entry_date = models.DateField(
        db_index=True,
    )

    description = models.TextField()

    source_type = models.CharField(
        max_length=20,
        choices=SourceType.choices,
        default=SourceType.MANUAL,
        db_index=True,
    )

    source_reference = models.CharField(
        max_length=100,
        blank=True,
        default="",
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
        db_index=True,
    )

    created_by = models.ForeignKey(
        "accounts.User",
        on_delete=models.PROTECT,
        related_name="created_journal_entries",
    )

    posted_by = models.ForeignKey(
        "accounts.User",
        on_delete=models.PROTECT,
        related_name="posted_journal_entries",
        null=True,
        blank=True,
    )

    posted_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    reversal_of = models.OneToOneField(
        "self",
        on_delete=models.PROTECT,
        related_name="reversal_entry",
        null=True,
        blank=True,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:

        ordering = [
            "-entry_date",
            "-id",
        ]

        verbose_name = "Journal Entry"

        verbose_name_plural = "Journal Entries"

        constraints = [
            models.CheckConstraint(
                condition=Q(
                    status__in=[
                        "draft",
                        "posted",
                        "reversed",
                    ]
                ),
                name="journal_valid_status",
            ),

            models.CheckConstraint(
                condition=Q(
                    source_type__in=[
                        "manual",
                        "opening",
                        "exchange",
                        "remittance",
                        "treasury",
                        "customer",
                        "partner",
                        "expense",
                        "settlement",
                        "reversal",
                    ]
                ),
                name="journal_valid_source",
            ),

            models.CheckConstraint(
                condition=(
                    Q(
                        status="draft",
                        posted_at__isnull=True,
                        posted_by__isnull=True,
                    )
                    |
                    Q(
                        status__in=["posted", "reversed"],
                        posted_at__isnull=False,
                        posted_by__isnull=False,
                    )
                ),
                name="journal_valid_posting_metadata",
            ),

            models.CheckConstraint(
                condition=~Q(
                    reversal_of=models.F("id")
                ),
                name="journal_cannot_reverse_itself",
            ),

            models.CheckConstraint(
                condition=(
                    Q(
                        source_type="reversal",
                        reversal_of__isnull=False,
                    )
                    |
                    (
                        ~Q(source_type="reversal")
                        & Q(reversal_of__isnull=True)
                    )
                ),
                name="journal_valid_reversal_source",
            ),
            models.UniqueConstraint(
                fields=[
                    "source_type",
                    "source_reference",
                ],
                condition=~Q(source_reference=""),
                name="journal_unique_source_reference",
            ),
        ]

        indexes = [
            models.Index(
                fields=["source_type", "source_reference"],
                name="journal_source_ref_idx",
            ),
        ]

    def __str__(self):
        return f"{self.entry_number} - {self.status}"


class JournalEntryLine(models.Model):

    journal_entry = models.ForeignKey(
        "accounting.JournalEntry",
        on_delete=models.PROTECT,
        related_name="lines",
    )

    account = models.ForeignKey(
        "accounting.Account",
        on_delete=models.PROTECT,
        related_name="journal_lines",
    )

    line_number = models.PositiveIntegerField()

    debit = models.DecimalField(
        max_digits=24,
        decimal_places=6,
        default=0,
    )

    credit = models.DecimalField(
        max_digits=24,
        decimal_places=6,
        default=0,
    )

    description = models.CharField(
        max_length=255,
        blank=True,
        default="",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    class Meta:

        ordering = [
            "journal_entry_id",
            "line_number",
        ]

        verbose_name = "Journal Entry Line"

        verbose_name_plural = "Journal Entry Lines"

        constraints = [

            models.CheckConstraint(
                condition=Q(
                    line_number__gt=0
                ),
                name="journal_line_positive_number",
            ),

            models.CheckConstraint(
                condition=Q(
                    debit__gte=0
                ),
                name="journal_line_nonnegative_debit",
            ),

            models.CheckConstraint(
                condition=Q(
                    credit__gte=0
                ),
                name="journal_line_nonnegative_credit",
            ),

            models.CheckConstraint(
                condition=(
                    Q(
                        debit__gt=0,
                        credit=0,
                    )
                    |
                    Q(
                        debit=0,
                        credit__gt=0,
                    )
                ),
                name="journal_line_single_positive_side",
            ),

            models.UniqueConstraint(
                fields=[
                    "journal_entry",
                    "line_number",
                ],
                name="journal_unique_line_number",
            ),

        ]

    @property
    def amount(self):

        if self.debit > 0:
            return self.debit

        return self.credit

    @property
    def side(self):

        if self.debit > 0:
            return "debit"

        return "credit"

    def __str__(self):

        return (
            f"{self.journal_entry.entry_number} - "
            f"Line {self.line_number} - "
            f"{self.account.code}"
        )


class JournalSequence(models.Model):

    year = models.PositiveIntegerField(
        unique=True,
    )

    last_number = models.PositiveBigIntegerField(
        default=0,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:

        ordering = ["-year"]

        verbose_name = "Journal Sequence"

        verbose_name_plural = "Journal Sequences"

        constraints = [
            models.CheckConstraint(
                condition=Q(
                    year__gte=1,
                    year__lte=9999,
                ),
                name="journal_sequence_valid_year",
            ),
            models.CheckConstraint(
                condition=Q(last_number__gte=0),
                name="journal_sequence_nonnegative_number",
            ),
        ]

    def __str__(self):

        return f"{self.year} - {self.last_number}"
