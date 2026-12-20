import uuid

from django.conf import settings
from django.db import models
from django.db.models import Q, F


class RemittanceDirection(models.TextChoices):

    INCOMING = "incoming", "Incoming"
    OUTGOING = "outgoing", "Outgoing"


class CommissionRule(models.Model):

    currency = models.ForeignKey(
        "currencies.Currency",
        on_delete=models.PROTECT,
        related_name="remittance_commission_rules",
    )

    direction = models.CharField(
        max_length=10,
        choices=RemittanceDirection.choices,
    )

    minimum_amount = models.DecimalField(
        max_digits=24,
        decimal_places=6,
    )

    maximum_amount = models.DecimalField(
        max_digits=24,
        decimal_places=6,
        null=True,
        blank=True,
    )

    commission_amount = models.DecimalField(
        max_digits=24,
        decimal_places=6,
    )

    is_active = models.BooleanField(
        default=True,
        db_index=True,
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_commission_rules",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:

        ordering = [
            "currency_id",
            "direction",
            "minimum_amount",
        ]

        constraints = [
            models.CheckConstraint(
                condition=Q(
                    direction__in=["incoming", "outgoing"]
                ),
                name="remittance_rule_valid_direction",
            ),
            models.CheckConstraint(
                condition=Q(minimum_amount__gte=0),
                name="remittance_rule_valid_minimum",
            ),
            models.CheckConstraint(
                condition=(
                    Q(maximum_amount__isnull=True)
                    | Q(maximum_amount__gt=F("minimum_amount"))
                ),
                name="remittance_rule_valid_range",
            ),
            models.CheckConstraint(
                condition=Q(commission_amount__gte=0),
                name="remittance_rule_valid_commission",
            ),
        ]

        indexes = [
            models.Index(
                fields=[
                    "currency",
                    "direction",
                    "is_active",
                    "minimum_amount",
                ],
                name="remit_commission_lookup_idx",
            ),
        ]

    def __str__(self):

        return (
            f"{self.currency.code} | "
            f"{self.direction} | "
            f"{self.minimum_amount} - "
            f"{self.maximum_amount}"
        )


class RemittanceSequence(models.Model):

    partner = models.ForeignKey(
        "partners.Partner",
        on_delete=models.PROTECT,
        related_name="remittance_sequences",
    )

    direction = models.CharField(
        max_length=10,
        choices=RemittanceDirection.choices,
    )

    last_number = models.PositiveBigIntegerField(
        default=0,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:

        constraints = [
            models.UniqueConstraint(
                fields=["partner", "direction"],
                name="remittance_unique_partner_sequence",
            ),
            models.CheckConstraint(
                condition=Q(
                    direction__in=["incoming", "outgoing"]
                ),
                name="remittance_sequence_valid_direction",
            ),
            models.CheckConstraint(
                condition=Q(last_number__gte=0),
                name="remittance_sequence_nonnegative",
            ),
        ]

    def __str__(self):

        return (
            f"{self.partner.code} | "
            f"{self.direction} | "
            f"{self.last_number}"
        )


class Remittance(models.Model):

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        PAID = "paid", "Paid"
        CANCELLED = "cancelled", "Cancelled"

    class CommissionMethod(models.TextChoices):
        ADDED = "added", "Added"
        DEDUCTED = "deducted", "Deducted"

    class CommissionMode(models.TextChoices):
        AUTOMATIC = "automatic", "Automatic"
        MANUAL = "manual", "Manual"

    reference = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        editable=False,
    )

    partner_account = models.ForeignKey(
        "partners.PartnerAccount",
        on_delete=models.PROTECT,
        related_name="remittances",
    )

    partner = models.ForeignKey(
        "partners.Partner",
        on_delete=models.PROTECT,
        related_name="remittances",
    )

    currency = models.ForeignKey(
        "currencies.Currency",
        on_delete=models.PROTECT,
        related_name="remittances",
    )

    direction = models.CharField(
        max_length=10,
        choices=RemittanceDirection.choices,
        db_index=True,
    )

    number = models.PositiveBigIntegerField()

    external_reference = models.CharField(
        max_length=100,
        blank=True,
        default="",
    )

    sender_name = models.CharField(max_length=150)

    sender_phone = models.CharField(
        max_length=30,
        blank=True,
        default="",
    )

    receiver_name = models.CharField(max_length=150)

    receiver_phone = models.CharField(
        max_length=30,
        blank=True,
        default="",
    )

    amount = models.DecimalField(
        max_digits=24,
        decimal_places=6,
    )

    commission_rule = models.ForeignKey(
        CommissionRule,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="remittances",
    )

    commission_mode = models.CharField(
        max_length=10,
        choices=CommissionMode.choices,
    )

    commission_method = models.CharField(
        max_length=10,
        choices=CommissionMethod.choices,
    )

    standard_commission = models.DecimalField(
        max_digits=24,
        decimal_places=6,
    )

    sender_commission = models.DecimalField(
        max_digits=24,
        decimal_places=6,
    )

    receiver_commission = models.DecimalField(
        max_digits=24,
        decimal_places=6,
    )

    commission_discount = models.DecimalField(
        max_digits=24,
        decimal_places=6,
        default=0,
    )

    total_commission = models.DecimalField(
        max_digits=24,
        decimal_places=6,
    )

    customer_amount = models.DecimalField(
        max_digits=24,
        decimal_places=6,
    )

    payout_amount = models.DecimalField(
        max_digits=24,
        decimal_places=6,
    )

    commission_reason = models.TextField(
        blank=True,
        default="",
    )

    commission_authorized_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="authorized_remittance_commissions",
    )

    status = models.CharField(
        max_length=15,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )

    business_date = models.DateField(db_index=True)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_remittances",
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    notes = models.TextField(
        blank=True,
        default="",
    )

    class Meta:

        ordering = ["-business_date", "-id"]

        constraints = [
            models.UniqueConstraint(
                fields=["partner", "direction", "number"],
                name="remittance_unique_partner_number",
            ),
            models.UniqueConstraint(
                fields=["partner", "direction", "external_reference"],
                condition=~Q(external_reference=""),
                name="remittance_unique_external_reference",
            ),
            models.CheckConstraint(
                condition=Q(direction__in=["incoming", "outgoing"]),
                name="remittance_valid_direction",
            ),
            models.CheckConstraint(
                condition=Q(status__in=["pending", "paid", "cancelled"]),
                name="remittance_valid_status",
            ),
            models.CheckConstraint(
                condition=Q(number__gt=0),
                name="remittance_positive_number",
            ),
            models.CheckConstraint(
                condition=Q(amount__gt=0),
                name="remittance_positive_amount",
            ),
            models.CheckConstraint(
                condition=Q(
                    standard_commission__gte=0,
                    sender_commission__gte=0,
                    receiver_commission__gte=0,
                    commission_discount__gte=0,
                    total_commission__gte=0,
                ),
                name="remittance_nonnegative_commissions",
            ),
            models.CheckConstraint(
                condition=Q(
                    total_commission=(
                        F("sender_commission")
                        + F("receiver_commission")
                    )
                ),
                name="remittance_valid_commission_total",
            ),
            models.CheckConstraint(
                condition=Q(
                    standard_commission=(
                        F("total_commission")
                        + F("commission_discount")
                    )
                ),
                name="remittance_valid_discount",
            ),
            models.CheckConstraint(
                condition=Q(
                    customer_amount__gt=0,
                    payout_amount__gt=0,
                ),
                name="remittance_positive_payment_amounts",
            ),
            models.CheckConstraint(
                condition=(
                    Q(
                        commission_method="added",
                        customer_amount=F("amount") + F("total_commission"),
                        payout_amount=F("amount"),
                    )
                    | Q(
                        commission_method="deducted",
                        customer_amount=F("amount"),
                        payout_amount=F("amount") - F("total_commission"),
                    )
                ),
                name="remittance_valid_payment_calculation",
            ),
            models.CheckConstraint(
                condition=(
                    Q(
                        commission_mode="automatic",
                        commission_rule__isnull=False,
                    )
                    | Q(
                        commission_mode="manual",
                        commission_rule__isnull=True,
                    )
                ),
                name="remittance_valid_commission_mode",
            ),
            models.CheckConstraint(
                condition=(
                    Q(
                        commission_mode="automatic",
                        commission_discount=0,
                    )
                    | (
                        Q(commission_authorized_by__isnull=False)
                        & ~Q(commission_reason="")
                    )
                ),
                name="remittance_commission_authorization",
            ),
        ]

        indexes = [
            models.Index(
                fields=["partner", "direction", "-business_date"],
                name="remit_partner_date_idx",
            ),
            models.Index(
                fields=["status", "-business_date"],
                name="remit_status_date_idx",
            ),
        ]

    def __str__(self):

        return (
            f"{self.partner.code} | "
            f"{self.direction} | "
            f"#{self.number}"
        )


class RemittancePayment(models.Model):

    class Operation(models.TextChoices):
        REGISTRATION = "registration", "Registration"
        PAYOUT = "payout", "Payout"
        REFUND = "refund", "Refund"
        CANCELLATION = "cancellation", "Cancellation"

    reference = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        editable=False,
    )

    remittance = models.ForeignKey(
        Remittance,
        on_delete=models.PROTECT,
        related_name="payments",
    )

    operation = models.CharField(
        max_length=20,
        choices=Operation.choices,
    )

    amount = models.DecimalField(
        max_digits=24,
        decimal_places=6,
    )

    session = models.ForeignKey(
        "treasury.CashSession",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="remittance_payments",
    )

    cash_transaction = models.OneToOneField(
        "treasury.CashTransaction",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="remittance_payment",
    )

    journal_entry = models.OneToOneField(
        "accounting.JournalEntry",
        on_delete=models.PROTECT,
        related_name="remittance_payment",
    )

    allocation_journal = models.OneToOneField(
        "accounting.JournalEntry",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="remittance_allocation",
    )

    business_date = models.DateField(db_index=True)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_remittance_payments",
    )

    created_at = models.DateTimeField(auto_now_add=True)

    notes = models.TextField(
        blank=True,
        default="",
    )

    class Meta:

        ordering = ["-created_at", "-id"]

        constraints = [
            models.UniqueConstraint(
                fields=["remittance", "operation"],
                name="remittance_unique_payment_operation",
            ),
            models.CheckConstraint(
                condition=Q(amount__gt=0),
                name="remittance_payment_positive_amount",
            ),
            models.CheckConstraint(
                condition=Q(
                    operation__in=[
                        "registration",
                        "payout",
                        "refund",
                        "cancellation",
                    ]
                ),
                name="remittance_payment_valid_operation",
            ),
            models.CheckConstraint(
                condition=(
                    Q(
                        cash_transaction__isnull=True,
                        session__isnull=True,
                    )
                    | Q(
                        cash_transaction__isnull=False,
                        session__isnull=False,
                    )
                ),
                name="remittance_payment_cash_metadata",
            ),
        ]

    def __str__(self):

        return (
            f"{self.remittance_id} | "
            f"{self.operation} | "
            f"{self.amount}"
        )


class RemittanceEvent(models.Model):

    class EventType(models.TextChoices):
        CREATED = "created", "Created"
        PAID = "paid", "Paid"
        CONFIRMED = "confirmed", "Confirmed"
        CANCELLED = "cancelled", "Cancelled"
        REFUNDED = "refunded", "Refunded"

    remittance = models.ForeignKey(
        Remittance,
        on_delete=models.PROTECT,
        related_name="events",
    )

    event_type = models.CharField(
        max_length=20,
        choices=EventType.choices,
    )

    previous_status = models.CharField(
        max_length=15,
        blank=True,
        default="",
    )

    new_status = models.CharField(
        max_length=15,
        choices=Remittance.Status.choices,
    )

    performed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="performed_remittance_events",
    )

    performed_at = models.DateTimeField(
        auto_now_add=True,
    )

    description = models.TextField(
        blank=True,
        default="",
    )

    class Meta:

        ordering = ["performed_at", "id"]

        constraints = [
            models.CheckConstraint(
                condition=Q(
                    event_type__in=[
                        "created",
                        "paid",
                        "confirmed",
                        "cancelled",
                        "refunded",
                    ]
                ),
                name="remittance_event_valid_type",
            ),
            models.CheckConstraint(
                condition=Q(
                    previous_status__in=[
                        "",
                        "pending",
                        "paid",
                        "cancelled",
                    ]
                ),
                name="remittance_event_previous_status",
            ),
            models.CheckConstraint(
                condition=Q(
                    new_status__in=[
                        "pending",
                        "paid",
                        "cancelled",
                    ]
                ),
                name="remittance_event_new_status",
            ),
        ]

    def __str__(self):

        return (
            f"{self.remittance_id} | "
            f"{self.event_type}"
        )
