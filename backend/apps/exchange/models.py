import uuid

from django.conf import settings
from django.db import models
from django.db.models import F, Q


class ExchangeTransaction(models.Model):

    class TransactionType(models.TextChoices):
        BUY = "buy", "Buy"
        SELL = "sell", "Sell"

    reference = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        editable=False,
    )

    transaction_type = models.CharField(
        max_length=10,
        choices=TransactionType.choices,
        db_index=True,
    )

    session = models.ForeignKey(
        "treasury.CashSession",
        on_delete=models.PROTECT,
        related_name="exchange_transactions",
    )

    exchange_rate = models.ForeignKey(
        "currencies.ExchangeRate",
        on_delete=models.PROTECT,
        related_name="exchange_transactions",
    )

    base_currency = models.ForeignKey(
        "currencies.Currency",
        on_delete=models.PROTECT,
        related_name="base_exchange_transactions",
    )

    quote_currency = models.ForeignKey(
        "currencies.Currency",
        on_delete=models.PROTECT,
        related_name="quote_exchange_transactions",
    )

    base_amount = models.DecimalField(
        max_digits=24,
        decimal_places=6,
    )

    quote_amount = models.DecimalField(
        max_digits=24,
        decimal_places=6,
    )

    applied_rate = models.DecimalField(
        max_digits=20,
        decimal_places=8,
    )

    unit_quantity = models.PositiveIntegerField(
        default=1,
    )

    incoming_movement = models.OneToOneField(
        "treasury.CashTransaction",
        on_delete=models.PROTECT,
        related_name="incoming_exchange",
    )

    outgoing_movement = models.OneToOneField(
        "treasury.CashTransaction",
        on_delete=models.PROTECT,
        related_name="outgoing_exchange",
    )

    business_date = models.DateField(
        db_index=True,
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_exchange_transactions",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    notes = models.TextField(
        blank=True,
        default="",
    )

    class Meta:
        ordering = ["-business_date", "-id"]

        verbose_name = "Exchange Transaction"
        verbose_name_plural = "Exchange Transactions"

        constraints = [
            models.CheckConstraint(
                condition=Q(
                    transaction_type__in=["buy", "sell"],
                ),
                name="exchange_valid_type",
            ),
            models.CheckConstraint(
                condition=~Q(
                    base_currency=F("quote_currency"),
                ),
                name="exchange_distinct_currencies",
            ),
            models.CheckConstraint(
                condition=Q(base_amount__gt=0),
                name="exchange_positive_base_amount",
            ),
            models.CheckConstraint(
                condition=Q(quote_amount__gt=0),
                name="exchange_positive_quote_amount",
            ),
            models.CheckConstraint(
                condition=Q(applied_rate__gt=0),
                name="exchange_positive_rate",
            ),
            models.CheckConstraint(
                condition=Q(unit_quantity__gt=0),
                name="exchange_positive_units",
            ),
            models.CheckConstraint(
                condition=~Q(
                    incoming_movement=F("outgoing_movement"),
                ),
                name="exchange_distinct_movements",
            ),
        ]

        indexes = [
            models.Index(
                fields=["session", "-business_date"],
                name="exchange_session_date_idx",
            ),
            models.Index(
                fields=[
                    "base_currency",
                    "quote_currency",
                    "-business_date",
                ],
                name="exchange_pair_date_idx",
            ),
            models.Index(
                fields=[
                    "transaction_type",
                    "-business_date",
                ],
                name="exchange_type_date_idx",
            ),
        ]

    def __str__(self):
        return (
            f"{self.transaction_type.upper()} | "
            f"{self.base_amount} {self.base_currency.code} | "
            f"{self.quote_amount} {self.quote_currency.code}"
        )
