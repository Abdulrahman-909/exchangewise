import re

from rest_framework import serializers

from apps.treasury.serializers import (
    StrictSerializer,
    PositiveIDField,
)

from .models import (
    IncomeExpenseCategory,
    IncomeExpenseTransaction,
)


class ExpenseMoneyField(serializers.DecimalField):

    def to_internal_value(self, data):

        if not isinstance(data, str) or not re.fullmatch(
            r"[0-9]+(?:\.[0-9]+)?",
            data,
        ):

            raise serializers.ValidationError(
                "Money must be supplied as a decimal string."
            )

        return super().to_internal_value(data)


class PaginationSerializer(StrictSerializer):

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


class CategoryCreateSerializer(StrictSerializer):

    code = serializers.RegexField(
        regex=r"^[A-Za-z0-9][A-Za-z0-9_-]{0,19}$",
        max_length=20,
    )

    name_en = serializers.CharField(
        max_length=150,
    )

    name_fa = serializers.CharField(
        max_length=150,
        required=False,
        allow_blank=True,
        default="",
    )

    kind = serializers.ChoiceField(
        choices=IncomeExpenseCategory.Kind.values,
    )

    description = serializers.CharField(
        max_length=1000,
        required=False,
        allow_blank=True,
        default="",
    )


class CategoryPatchSerializer(StrictSerializer):

    name_en = serializers.CharField(
        max_length=150,
        required=False,
    )

    name_fa = serializers.CharField(
        max_length=150,
        required=False,
        allow_blank=True,
    )

    description = serializers.CharField(
        max_length=1000,
        required=False,
        allow_blank=True,
    )

    is_active = serializers.BooleanField(
        required=False,
    )

    def validate(self, attrs):

        if not attrs:

            raise serializers.ValidationError(
                "At least one field is required."
            )

        return attrs


class CategoryFilterSerializer(PaginationSerializer):

    kind = serializers.ChoiceField(
        choices=IncomeExpenseCategory.Kind.values,
        required=False,
    )

    is_active = serializers.BooleanField(
        required=False,
    )

    search = serializers.CharField(
        max_length=150,
        required=False,
    )


class CategoryResponseSerializer(serializers.ModelSerializer):

    created_by = serializers.CharField(
        source="created_by.username",
        read_only=True,
    )

    class Meta:

        model = IncomeExpenseCategory

        fields = (

            "id",

            "code",

            "name_en",

            "name_fa",

            "kind",

            "description",

            "is_active",

            "created_by_id",

            "created_by",

            "created_at",

            "updated_at",
        )

        read_only_fields = fields


class IncomeExpenseCreateSerializer(StrictSerializer):

    reference = serializers.UUIDField()

    category_id = PositiveIDField()

    currency_id = PositiveIDField()

    operation = serializers.ChoiceField(
        choices=["income", "expense"],
    )

    amount = ExpenseMoneyField(

        max_digits=24,

        decimal_places=6,
    )

    session_id = PositiveIDField()

    external_reference = serializers.CharField(
        max_length=100,
        required=False,
        allow_blank=True,
        default="",
    )

    notes = serializers.CharField(
        max_length=1000,
        required=False,
        allow_blank=True,
        default="",
    )

    def validate(self, attrs):

        if attrs["amount"] <= 0:

            raise serializers.ValidationError({

                "amount": "Amount must be greater than zero.",
            })

        return attrs


class IncomeExpenseReversalSerializer(StrictSerializer):

    reference = serializers.UUIDField()

    session_id = PositiveIDField()

    reason = serializers.CharField(

        max_length=1000,

        trim_whitespace=True,

        allow_blank=False,
    )


class TransactionFilterSerializer(PaginationSerializer):

    reference = serializers.UUIDField(
        required=False,
    )

    category_id = PositiveIDField(
        required=False,
    )

    currency_id = PositiveIDField(
        required=False,
    )

    category_kind = serializers.ChoiceField(

        choices=IncomeExpenseCategory.Kind.values,

        required=False,
    )

    operation = serializers.ChoiceField(

        choices=IncomeExpenseTransaction.Operation.values,

        required=False,
    )

    date_from = serializers.DateField(
        required=False,
    )

    date_to = serializers.DateField(
        required=False,
    )

    search = serializers.CharField(
        max_length=150,
        required=False,
    )

    def validate(self, attrs):

        start = attrs.get("date_from")

        end = attrs.get("date_to")

        if start and end and start > end:

            raise serializers.ValidationError(
                "End date cannot precede start date."
            )

        return attrs


class TransactionResponseSerializer(serializers.ModelSerializer):

    amount = serializers.DecimalField(

        max_digits=24,

        decimal_places=6,

        coerce_to_string=True,

        read_only=True,
    )

    category_code = serializers.CharField(

        source="category.code",

        read_only=True,
    )

    category_name_en = serializers.CharField(

        source="category.name_en",

        read_only=True,
    )

    category_name_fa = serializers.CharField(

        source="category.name_fa",

        read_only=True,
    )

    category_kind = serializers.CharField(

        source="category.kind",

        read_only=True,
    )

    currency_code = serializers.CharField(

        source="currency.code",

        read_only=True,
    )

    register_code = serializers.CharField(

        source="session.register.code",

        read_only=True,
    )

    cash_operation = serializers.CharField(

        source="cash_transaction.transaction_type",

        read_only=True,
    )

    journal_entry_id = serializers.IntegerField(

        source="cash_transaction.journal_entry_id",

        read_only=True,
    )

    journal_number = serializers.CharField(

        source="cash_transaction.journal_entry.entry_number",

        read_only=True,
    )

    created_by = serializers.CharField(

        source="created_by.username",

        read_only=True,
    )

    reversal_transaction_id = serializers.SerializerMethodField()

    def get_reversal_transaction_id(self, obj):

        reversal = getattr(obj, "reversal", None)

        return reversal.pk if reversal else None

    class Meta:

        model = IncomeExpenseTransaction

        fields = (

            "id",

            "reference",

            "category_id",

            "category_code",

            "category_name_en",

            "category_name_fa",

            "category_kind",

            "currency_id",

            "currency_code",

            "operation",

            "amount",

            "reversal_of_id",

            "reversal_transaction_id",

            "session_id",

            "register_code",

            "cash_transaction_id",

            "cash_operation",

            "journal_entry_id",

            "journal_number",

            "business_date",

            "external_reference",

            "notes",

            "created_by_id",

            "created_by",

            "created_at",
        )

        read_only_fields = fields
