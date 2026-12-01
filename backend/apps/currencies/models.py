
from django.core.validators import (
    MaxValueValidator,
    RegexValidator,
)
from django.db import models


class Currency(models.Model):

    code = models.CharField(
        max_length=3,
        unique=True,
        validators=[
            RegexValidator(
                regex=r"\A[A-Z]{3}\Z",
                message="Currency code must contain three uppercase letters.",
            ),
        ],
    )

    name_en = models.CharField(
        max_length=100,
    )

    name_fa = models.CharField(
        max_length=100,
    )

    symbol = models.CharField(
        max_length=10,
        blank=True,
        default="",
    )

    decimal_places = models.PositiveSmallIntegerField(
        default=2,
        validators=[
            MaxValueValidator(6),
        ],
    )

    is_active = models.BooleanField(
        default=True,
        db_index=True,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:

        ordering = ["code"]

        verbose_name = "Currency"

        verbose_name_plural = "Currencies"

        constraints = [
            models.CheckConstraint(
                condition=models.Q(
                    decimal_places__gte=0,
                    decimal_places__lte=6,
                ),
                name="currency_valid_decimal_places",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    code__regex=r"^[A-Z]{3}$",
                ),
                name="currency_valid_code",
            ),
        ]

    def __str__(self):

        return f"{self.code} - {self.name_en}"

class ExchangeRate(models.Model):

    base_currency = models.ForeignKey(
        Currency,
        on_delete=models.PROTECT,
        related_name="base_exchange_rates",
    )

    quote_currency = models.ForeignKey(
        Currency,
        on_delete=models.PROTECT,
        related_name="quote_exchange_rates",
    )

    unit_quantity = models.PositiveIntegerField(
        default=1,
    )

    buy_rate = models.DecimalField(
        max_digits=20,
        decimal_places=8,
    )

    sell_rate = models.DecimalField(
        max_digits=20,
        decimal_places=8,
    )

    effective_at = models.DateTimeField(
        db_index=True,
    )

    created_by = models.ForeignKey(
        "accounts.User",
        on_delete=models.PROTECT,
        related_name="recorded_exchange_rates",
    )

    notes = models.TextField(
        blank=True,
        default="",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    class Meta:

        ordering = ["-effective_at", "-id"]

        verbose_name = "Exchange Rate"

        verbose_name_plural = "Exchange Rates"

        constraints = [
            models.CheckConstraint(
                condition=~models.Q(
                    base_currency=models.F("quote_currency"),
                ),
                name="exchange_rate_distinct_currencies",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    unit_quantity__gt=0,
                ),
                name="exchange_rate_positive_units",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    buy_rate__gt=0,
                ),
                name="exchange_rate_positive_buy",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    sell_rate__gt=0,
                ),
                name="exchange_rate_positive_sell",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    sell_rate__gte=models.F("buy_rate"),
                ),
                name="exchange_rate_valid_spread",
            ),
        ]

        indexes = [
            models.Index(
                fields=[
                    "base_currency",
                    "quote_currency",
                    "-effective_at",
                ],
                name="exchange_rate_pair_time_idx",
            ),
        ]

    def __str__(self):

        return (
            f"{self.unit_quantity} "
            f"{self.base_currency.code}/"
            f"{self.quote_currency.code} | "
            f"Buy: {self.buy_rate} | "
            f"Sell: {self.sell_rate}"
        )
