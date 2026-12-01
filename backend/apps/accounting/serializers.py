import re

from rest_framework import serializers

from apps.accounting.models import (
    Account,
    JournalEntry,
    JournalEntryLine,
)


class AccountSerializer(serializers.ModelSerializer):

    currency_code = serializers.CharField(
        source="currency.code",
        read_only=True,
        allow_null=True,
    )

    parent_code = serializers.CharField(
        source="parent.code",
        read_only=True,
        allow_null=True,
    )

    normal_balance = serializers.CharField(
        read_only=True,
    )

    class Meta:

        model = Account

        fields = (
            "id",
            "code",
            "name_en",
            "name_fa",
            "account_type",
            "currency",
            "currency_code",
            "parent",
            "parent_code",
            "normal_balance",
            "is_postable",
            "is_system",
            "is_active",
            "description",
            "created_at",
            "updated_at",
        )

        read_only_fields = fields


class JournalEntryLineSerializer(
    serializers.ModelSerializer
):

    account_code = serializers.CharField(
        source="account.code",
        read_only=True,
    )

    account_name = serializers.CharField(
        source="account.name_en",
        read_only=True,
    )

    currency_code = serializers.CharField(
        source="account.currency.code",
        read_only=True,
        allow_null=True,
    )

    debit = serializers.DecimalField(
        max_digits=24,
        decimal_places=6,
        coerce_to_string=True,
        read_only=True,
    )

    credit = serializers.DecimalField(
        max_digits=24,
        decimal_places=6,
        coerce_to_string=True,
        read_only=True,
    )

    class Meta:

        model = JournalEntryLine

        fields = (
            "id",
            "line_number",
            "account",
            "account_code",
            "account_name",
            "currency_code",
            "debit",
            "credit",
            "description",
            "created_at",
        )

        read_only_fields = fields


class JournalEntryListSerializer(
    serializers.ModelSerializer
):

    created_by_username = serializers.CharField(
        source="created_by.username",
        read_only=True,
    )

    posted_by_username = serializers.CharField(
        source="posted_by.username",
        read_only=True,
        allow_null=True,
    )

    class Meta:

        model = JournalEntry

        fields = (
            "id",
            "entry_number",
            "entry_date",
            "description",
            "source_type",
            "source_reference",
            "status",
            "created_by",
            "created_by_username",
            "posted_by",
            "posted_by_username",
            "posted_at",
            "reversal_of",
            "created_at",
            "updated_at",
        )

        read_only_fields = fields


class JournalEntryDetailSerializer(
    JournalEntryListSerializer
):

    lines = JournalEntryLineSerializer(
        many=True,
        read_only=True,
    )

    class Meta(JournalEntryListSerializer.Meta):

        fields = (
            JournalEntryListSerializer.Meta.fields
            + ("lines",)
        )

        read_only_fields = fields


class StrictIntegerField(serializers.IntegerField):

    def to_internal_value(self, data):

        if type(data) is not int:

            raise serializers.ValidationError(
                "An integer value is required."
            )

        return super().to_internal_value(data)


class StrictCharField(serializers.CharField):

    def to_internal_value(self, data):

        if not isinstance(data, str):

            raise serializers.ValidationError(
                "A string value is required."
            )

        return super().to_internal_value(data)


class FinancialAmountField(serializers.DecimalField):

    def to_internal_value(self, data):

        if not isinstance(data, str):
            raise serializers.ValidationError(
                "Financial amounts must be provided as strings."
            )

        if re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", data) is None:

            raise serializers.ValidationError(
                "Use a plain non-negative decimal string."
            )

        return super().to_internal_value(data)


class JournalLineInputSerializer(serializers.Serializer):

    account_id = StrictIntegerField(
        min_value=1,
    )

    debit = FinancialAmountField(
        max_digits=24,
        decimal_places=6,
        min_value=0,
        default="0",
    )

    credit = FinancialAmountField(
        max_digits=24,
        decimal_places=6,
        min_value=0,
        default="0",
    )

    description = StrictCharField(
        max_length=255,
        required=False,
        allow_blank=True,
        default="",
    )

    def validate(self, attrs):

        from decimal import Decimal

        debit = Decimal(attrs["debit"])
        credit = Decimal(attrs["credit"])

        if not debit.is_finite() or not credit.is_finite():

            raise serializers.ValidationError(
                "Financial amounts must be finite."
            )

        if debit > 0 and credit > 0:

            raise serializers.ValidationError(
                "A journal line cannot contain both debit and credit."
            )

        if debit == 0 and credit == 0:

            raise serializers.ValidationError(
                "A journal line must contain a positive amount."
            )

        attrs["debit"] = debit
        attrs["credit"] = credit

        return attrs


class JournalEntryCreateSerializer(serializers.Serializer):

    entry_date = serializers.DateField(
        required=False,
    )

    description = StrictCharField(
        max_length=1000,
        allow_blank=False,
        trim_whitespace=True,
    )

    source_type = serializers.ChoiceField(
        choices=(
            JournalEntry.SourceType.MANUAL,
            JournalEntry.SourceType.OPENING,
        ),
        default=JournalEntry.SourceType.MANUAL,
    )

    source_reference = StrictCharField(
        max_length=100,
        allow_blank=False,
        trim_whitespace=True,
    )

    lines = JournalLineInputSerializer(
        many=True,
        min_length=2,
        max_length=1000,
    )

    def validate_entry_date(self, value):

        from django.utils import timezone

        if value > timezone.localdate():

            raise serializers.ValidationError(
                "Journal entry date cannot be in the future."
            )

        return value


class JournalReversalSerializer(serializers.Serializer):

    reason = StrictCharField(
        max_length=1000,
        allow_blank=False,
        trim_whitespace=True,
    )

    reversal_date = serializers.DateField(
        required=False,
    )

    def validate_reversal_date(self, value):

        from django.utils import timezone

        if value > timezone.localdate():

            raise serializers.ValidationError(
                "Reversal date cannot be in the future."
            )

        return value


class AccountBalanceSerializer(serializers.Serializer):

    account_id = serializers.IntegerField(
        read_only=True,
    )

    account_code = serializers.CharField(
        read_only=True,
    )

    account_name = serializers.CharField(
        read_only=True,
    )

    account_type = serializers.CharField(
        read_only=True,
    )

    currency = serializers.CharField(
        read_only=True,
    )

    normal_balance = serializers.CharField(
        read_only=True,
    )

    total_debit = serializers.DecimalField(
        max_digits=50,
        decimal_places=6,
        coerce_to_string=True,
        read_only=True,
    )

    total_credit = serializers.DecimalField(
        max_digits=50,
        decimal_places=6,
        coerce_to_string=True,
        read_only=True,
    )

    balance = serializers.DecimalField(
        max_digits=50,
        decimal_places=6,
        coerce_to_string=True,
        read_only=True,
    )

    as_of = serializers.DateField(
        read_only=True,
        allow_null=True,
    )


class BalanceQuerySerializer(serializers.Serializer):

    as_of = serializers.DateField(
        required=False,
    )

    currency_code = serializers.RegexField(
        regex=r"^[A-Z]{3}$",
        required=False,
        max_length=3,
    )

    include_inactive = serializers.BooleanField(
        required=False,
        default=False,
    )


class AccountBalanceQuerySerializer(serializers.Serializer):

    as_of = serializers.DateField(
        required=False,
    )
