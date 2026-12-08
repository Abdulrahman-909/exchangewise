from rest_framework import serializers

from apps.treasury.serializers import (
    StrictSerializer,
    PositiveIDField,
    FinancialAmountField,
)

from .models import ExchangeTransaction


class ExchangePreviewSerializer(StrictSerializer):

    transaction_type = serializers.ChoiceField(
        choices=ExchangeTransaction.TransactionType.choices,
    )

    exchange_rate_id = PositiveIDField()

    base_amount = FinancialAmountField(
        max_digits=24,
        decimal_places=6,
        min_value=0,
    )

    def validate_base_amount(self, value):

        if value <= 0:
            raise serializers.ValidationError(
                "Amount must be greater than zero."
            )

        return value


class ExchangeCreateSerializer(ExchangePreviewSerializer):

    reference = serializers.UUIDField()
    session_id = PositiveIDField()

    notes = serializers.CharField(
        max_length=1000,
        required=False,
        allow_blank=True,
        default="",
    )


class ExchangeFilterSerializer(StrictSerializer):

    register_id = PositiveIDField(required=False)
    session_id = PositiveIDField(required=False)
    base_currency_id = PositiveIDField(required=False)
    quote_currency_id = PositiveIDField(required=False)

    reference = serializers.UUIDField(required=False)

    transaction_type = serializers.ChoiceField(
        choices=ExchangeTransaction.TransactionType.choices,
        required=False,
    )

    date_from = serializers.DateField(required=False)
    date_to = serializers.DateField(required=False)

    page = PositiveIDField(
        required=False,
        default=1,
    )

    page_size = serializers.IntegerField(
        min_value=1,
        max_value=100,
        required=False,
        default=25,
    )

    def validate(self, attrs):

        date_from = attrs.get("date_from")
        date_to = attrs.get("date_to")

        if date_from and date_to and date_from > date_to:
            raise serializers.ValidationError({
                "date_to": "End date cannot precede start date."
            })

        return attrs


class ExchangeResponseSerializer(serializers.ModelSerializer):

    register_id = serializers.IntegerField(
        source="session.register_id",
        read_only=True,
    )

    register_code = serializers.CharField(
        source="session.register.code",
        read_only=True,
    )

    base_currency = serializers.CharField(
        source="base_currency.code",
        read_only=True,
    )

    quote_currency = serializers.CharField(
        source="quote_currency.code",
        read_only=True,
    )

    created_by = serializers.CharField(
        source="created_by.username",
        read_only=True,
    )

    incoming_journal_number = serializers.CharField(
        source="incoming_movement.journal_entry.entry_number",
        read_only=True,
    )

    outgoing_journal_number = serializers.CharField(
        source="outgoing_movement.journal_entry.entry_number",
        read_only=True,
    )

    base_amount = serializers.DecimalField(
        max_digits=24,
        decimal_places=6,
        coerce_to_string=True,
        read_only=True,
    )

    quote_amount = serializers.DecimalField(
        max_digits=24,
        decimal_places=6,
        coerce_to_string=True,
        read_only=True,
    )

    applied_rate = serializers.DecimalField(
        max_digits=20,
        decimal_places=8,
        coerce_to_string=True,
        read_only=True,
    )

    class Meta:

        model = ExchangeTransaction

        fields = (
            "id",
            "reference",
            "transaction_type",
            "session_id",
            "register_id",
            "register_code",
            "exchange_rate_id",
            "base_currency_id",
            "base_currency",
            "quote_currency_id",
            "quote_currency",
            "base_amount",
            "quote_amount",
            "applied_rate",
            "unit_quantity",
            "incoming_movement_id",
            "outgoing_movement_id",
            "incoming_journal_number",
            "outgoing_journal_number",
            "business_date",
            "created_by_id",
            "created_by",
            "created_at",
            "notes",
        )

        read_only_fields = fields
