
from decimal import Decimal

from django.utils import timezone
from rest_framework import serializers

from .models import Currency, ExchangeRate


class CurrencySerializer(serializers.ModelSerializer):

    class Meta:

        model = Currency

        fields = (
            "id",
            "code",
            "name_en",
            "name_fa",
            "symbol",
            "decimal_places",
            "is_active",
            "created_at",
            "updated_at",
        )

        read_only_fields = fields


class ExchangeRateSerializer(serializers.ModelSerializer):

    base_currency_code = serializers.CharField(
        source="base_currency.code",
        read_only=True,
    )

    quote_currency_code = serializers.CharField(
        source="quote_currency.code",
        read_only=True,
    )

    created_by_username = serializers.CharField(
        source="created_by.username",
        read_only=True,
    )

    class Meta:

        model = ExchangeRate

        fields = (
            "id",
            "base_currency",
            "base_currency_code",
            "quote_currency",
            "quote_currency_code",
            "unit_quantity",
            "buy_rate",
            "sell_rate",
            "effective_at",
            "created_by",
            "created_by_username",
            "notes",
            "created_at",
        )

        read_only_fields = fields


class ExchangeRateCreateSerializer(serializers.ModelSerializer):

    base_currency = serializers.PrimaryKeyRelatedField(
        queryset=Currency.objects.filter(is_active=True),
    )

    quote_currency = serializers.PrimaryKeyRelatedField(
        queryset=Currency.objects.filter(is_active=True),
    )

    unit_quantity = serializers.IntegerField(
        min_value=1,
        max_value=2147483647,
        default=1,
    )

    buy_rate = serializers.DecimalField(
        max_digits=20,
        decimal_places=8,
        min_value=Decimal("0.00000001"),
    )

    sell_rate = serializers.DecimalField(
        max_digits=20,
        decimal_places=8,
        min_value=Decimal("0.00000001"),
    )

    effective_at = serializers.DateTimeField(
        default=timezone.now,
    )

    class Meta:

        model = ExchangeRate

        fields = (
            "base_currency",
            "quote_currency",
            "unit_quantity",
            "buy_rate",
            "sell_rate",
            "effective_at",
            "notes",
        )

    def validate(self, attrs):

        if self.instance is not None:
            raise serializers.ValidationError(
                "Existing exchange rates cannot be modified."
            )

        if attrs["base_currency"] == attrs["quote_currency"]:
            raise serializers.ValidationError({
                "quote_currency":
                    "Base and quote currencies must be different."
            })

        if attrs["sell_rate"] < attrs["buy_rate"]:
            raise serializers.ValidationError({
                "sell_rate":
                    "Selling rate cannot be lower than buying rate."
            })

        if attrs["effective_at"] > timezone.now():
            raise serializers.ValidationError({
                "effective_at":
                    "Exchange rate cannot have a future effective date."
            })

        return attrs
