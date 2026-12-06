from decimal import Decimal

from rest_framework import serializers

from .models import (
    CashRegister,
    CashRegisterAccount,
    CashSession,
    CashTransaction,
    CashCount,
)


class DecimalStringField(serializers.Field):

    def to_representation(self, value):

        if not isinstance(value, Decimal):
            raise TypeError("Expected a Decimal value.")

        if not value.is_finite():
            raise ValueError("Expected a finite Decimal value.")

        return format(value, "f")


class CashRegisterResponseSerializer(serializers.ModelSerializer):

    class Meta:

        model = CashRegister

        fields = (
            "id",
            "code",
            "name_en",
            "name_fa",
            "description",
            "is_active",
            "created_at",
            "updated_at",
        )

        read_only_fields = fields


class CashRegisterAccountResponseSerializer(
    serializers.ModelSerializer
):

    register_id = serializers.IntegerField(read_only=True)

    register_code = serializers.CharField(
        source="register.code",
        read_only=True,
    )

    register_name = serializers.CharField(
        source="register.name_en",
        read_only=True,
    )

    currency_id = serializers.IntegerField(read_only=True)

    currency = serializers.CharField(
        source="currency.code",
        read_only=True,
    )

    decimal_places = serializers.IntegerField(
        source="currency.decimal_places",
        read_only=True,
    )

    account_id = serializers.IntegerField(read_only=True)

    account_code = serializers.CharField(
        source="account.code",
        read_only=True,
    )

    account_name = serializers.CharField(
        source="account.name_en",
        read_only=True,
    )

    class Meta:

        model = CashRegisterAccount

        fields = (
            "id",
            "register_id",
            "register_code",
            "register_name",
            "currency_id",
            "currency",
            "decimal_places",
            "account_id",
            "account_code",
            "account_name",
            "is_active",
            "created_at",
        )

        read_only_fields = fields


class CashSessionResponseSerializer(
    serializers.ModelSerializer
):

    register_id = serializers.IntegerField(read_only=True)

    register_code = serializers.CharField(
        source="register.code",
        read_only=True,
    )

    register_name = serializers.CharField(
        source="register.name_en",
        read_only=True,
    )

    opened_by_id = serializers.IntegerField(read_only=True)

    opened_by = serializers.CharField(
        source="opened_by.username",
        read_only=True,
    )

    closed_by_id = serializers.IntegerField(
        read_only=True,
        allow_null=True,
    )

    closed_by = serializers.CharField(
        source="closed_by.username",
        read_only=True,
        allow_null=True,
    )

    discrepancy_approved_by_id = serializers.IntegerField(
        read_only=True,
        allow_null=True,
    )

    discrepancy_approved_by = serializers.CharField(
        source="discrepancy_approved_by.username",
        read_only=True,
        allow_null=True,
    )

    class Meta:

        model = CashSession

        fields = (
            "id",
            "register_id",
            "register_code",
            "register_name",
            "business_date",
            "status",
            "opened_by_id",
            "opened_by",
            "opened_at",
            "closed_by_id",
            "closed_by",
            "closed_at",
            "has_discrepancy",
            "discrepancy_reason",
            "discrepancy_approved_by_id",
            "discrepancy_approved_by",
            "discrepancy_approved_at",
            "notes",
        )

        read_only_fields = fields


class CashTransactionResponseSerializer(
    serializers.ModelSerializer
):

    source_account_id = serializers.IntegerField(
        read_only=True,
        allow_null=True,
    )

    destination_account_id = serializers.IntegerField(
        read_only=True,
        allow_null=True,
    )

    source_session_id = serializers.IntegerField(
        read_only=True,
        allow_null=True,
    )

    destination_session_id = serializers.IntegerField(
        read_only=True,
        allow_null=True,
    )

    source_register_code = serializers.CharField(
        source="source_account.register.code",
        read_only=True,
        allow_null=True,
    )

    destination_register_code = serializers.CharField(
        source="destination_account.register.code",
        read_only=True,
        allow_null=True,
    )

    currency_id = serializers.IntegerField(read_only=True)

    currency = serializers.CharField(
        source="currency.code",
        read_only=True,
    )

    amount = DecimalStringField(read_only=True)

    journal_entry_id = serializers.IntegerField(
        read_only=True,
    )

    journal_entry_number = serializers.CharField(
        source="journal_entry.entry_number",
        read_only=True,
    )

    created_by_id = serializers.IntegerField(read_only=True)

    created_by = serializers.CharField(
        source="created_by.username",
        read_only=True,
    )

    class Meta:

        model = CashTransaction

        fields = (
            "id",
            "reference",
            "transaction_type",
            "source_account_id",
            "destination_account_id",
            "source_session_id",
            "destination_session_id",
            "source_register_code",
            "destination_register_code",
            "currency_id",
            "currency",
            "amount",
            "transaction_date",
            "description",
            "journal_entry_id",
            "journal_entry_number",
            "created_by_id",
            "created_by",
            "created_at",
        )

        read_only_fields = fields


class CashCountResponseSerializer(serializers.Serializer):

    id = serializers.IntegerField(read_only=True)

    session_id = serializers.IntegerField(read_only=True)

    session_status = serializers.CharField(read_only=True)

    business_date = serializers.DateField(read_only=True)

    register_id = serializers.IntegerField(read_only=True)

    register_code = serializers.CharField(read_only=True)

    register_name = serializers.CharField(read_only=True)

    register_account_id = serializers.IntegerField(
        read_only=True,
    )

    account_id = serializers.IntegerField(read_only=True)

    account_code = serializers.CharField(read_only=True)

    currency_id = serializers.IntegerField(read_only=True)

    currency = serializers.CharField(read_only=True)

    count_type = serializers.CharField(read_only=True)

    expected_amount = DecimalStringField(read_only=True)

    counted_amount = DecimalStringField(read_only=True)

    difference = DecimalStringField(read_only=True)

    difference_status = serializers.CharField(read_only=True)

    counted_by_id = serializers.IntegerField(read_only=True)

    counted_by = serializers.CharField(read_only=True)

    counted_at = serializers.DateTimeField(read_only=True)

    notes = serializers.CharField(read_only=True)


class RegisterBalanceResponseSerializer(
    serializers.Serializer
):

    register_id = serializers.IntegerField(read_only=True)

    register_code = serializers.CharField(read_only=True)

    register_name = serializers.CharField(read_only=True)

    register_account_id = serializers.IntegerField(
        read_only=True,
    )

    account_id = serializers.IntegerField(read_only=True)

    account_code = serializers.CharField(read_only=True)

    account_name = serializers.CharField(read_only=True)

    currency_id = serializers.IntegerField(read_only=True)

    currency = serializers.CharField(read_only=True)

    total_debit = DecimalStringField(read_only=True)

    total_credit = DecimalStringField(read_only=True)

    balance = DecimalStringField(read_only=True)

    is_active = serializers.BooleanField(read_only=True)

    as_of = serializers.DateField(
        read_only=True,
        allow_null=True,
    )


class SessionBalanceResponseSerializer(
    serializers.Serializer
):

    session_id = serializers.IntegerField(read_only=True)

    session_status = serializers.CharField(read_only=True)

    business_date = serializers.DateField(read_only=True)

    register_id = serializers.IntegerField(read_only=True)

    register_code = serializers.CharField(read_only=True)

    register_account_id = serializers.IntegerField(
        read_only=True,
    )

    account_id = serializers.IntegerField(read_only=True)

    currency_id = serializers.IntegerField(read_only=True)

    currency = serializers.CharField(read_only=True)

    opening_balance = DecimalStringField(read_only=True)

    cash_in = DecimalStringField(read_only=True)

    cash_out = DecimalStringField(read_only=True)

    transfer_in = DecimalStringField(read_only=True)

    transfer_out = DecimalStringField(read_only=True)

    total_in = DecimalStringField(read_only=True)

    total_out = DecimalStringField(read_only=True)

    net_movement = DecimalStringField(read_only=True)

    expected_balance = DecimalStringField(read_only=True)
