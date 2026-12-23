import re
from decimal import localcontext

from rest_framework import serializers

from apps.treasury.serializers import (
    StrictSerializer,
    PositiveIDField,
)

from .models import CustomerTransaction
from .serializers import PaginationSerializer


class CustomerMoneyField(serializers.DecimalField):

    def to_internal_value(self, data):

        if not isinstance(data, str) or not re.fullmatch(
            r"[0-9]+(?:\.[0-9]+)?",
            data,
        ):
            raise serializers.ValidationError(
                "Money must be supplied as a decimal string."
            )

        return super().to_internal_value(data)


class CustomerTransactionCreateSerializer(StrictSerializer):

    reference = serializers.UUIDField()

    customer_account_id = PositiveIDField()

    operation = serializers.ChoiceField(
        choices=[
            "deposit",
            "withdrawal",
            "loan",
            "repayment",
        ],
    )

    amount = CustomerMoneyField(
        max_digits=24,
        decimal_places=6,
    )

    session_id = PositiveIDField()

    loan_id = PositiveIDField(
        required=False,
        allow_null=True,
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

        if attrs["operation"] == "repayment":

            if attrs.get("loan_id") is None:

                raise serializers.ValidationError({
                    "loan_id": "An original loan is required.",
                })

        elif attrs.get("loan_id") is not None:

            raise serializers.ValidationError({
                "loan_id": "Only repayments may reference a loan.",
            })

        return attrs


class CustomerReversalSerializer(StrictSerializer):

    reference = serializers.UUIDField()

    session_id = PositiveIDField()

    reason = serializers.CharField(
        max_length=1000,
        allow_blank=False,
        trim_whitespace=True,
    )


class CustomerTransactionFilterSerializer(PaginationSerializer):

    reference = serializers.UUIDField(required=False)

    customer_id = PositiveIDField(required=False)

    customer_account_id = PositiveIDField(required=False)

    currency_id = PositiveIDField(required=False)

    operation = serializers.ChoiceField(
        choices=CustomerTransaction.Operation.values,
        required=False,
    )

    date_from = serializers.DateField(required=False)
    date_to = serializers.DateField(required=False)

    outstanding_only = serializers.BooleanField(
        required=False,
        default=False,
    )

    def validate(self, attrs):

        start = attrs.get("date_from")
        end = attrs.get("date_to")

        if start and end and start > end:

            raise serializers.ValidationError(
                "End date cannot precede start date."
            )

        if (
            attrs.get("outstanding_only")
            and attrs.get("operation") not in (None, "loan")
        ):

            raise serializers.ValidationError(
                "Outstanding-only filtering requires loan operations."
            )

        return attrs


class CustomerTransactionResponseSerializer(serializers.ModelSerializer):

    amount = serializers.DecimalField(
        max_digits=24,
        decimal_places=6,
        coerce_to_string=True,
        read_only=True,
    )

    customer_id = serializers.IntegerField(
        source="customer_account.customer_id",
        read_only=True,
    )

    customer_code = serializers.CharField(
        source="customer_account.customer.code",
        read_only=True,
    )

    customer_name = serializers.CharField(
        source="customer_account.customer.name",
        read_only=True,
    )

    currency_id = serializers.IntegerField(
        source="customer_account.currency_id",
        read_only=True,
    )

    currency_code = serializers.CharField(
        source="customer_account.currency.code",
        read_only=True,
    )

    register_code = serializers.CharField(
        source="session.register.code",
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

    cash_operation = serializers.CharField(
        source="cash_transaction.transaction_type",
        read_only=True,
    )

    created_by = serializers.CharField(
        source="created_by.username",
        read_only=True,
    )

    reversal_transaction_id = serializers.SerializerMethodField()

    outstanding_amount = serializers.SerializerMethodField()

    def get_reversal_transaction_id(self, obj):

        reversal = getattr(obj, "reversal", None)

        return reversal.pk if reversal else None

    def get_outstanding_amount(self, obj):

        if obj.operation != "loan":
            return None

        if getattr(obj, "reversal", None) is not None:
            return "0"

        with localcontext() as context:

            context.prec = 50

            return format(
                obj.amount - obj.effective_repaid,
                "f",
            )

    class Meta:

        model = CustomerTransaction

        fields = (
            "id",
            "reference",
            "customer_account_id",
            "customer_id",
            "customer_code",
            "customer_name",
            "currency_id",
            "currency_code",
            "operation",
            "amount",
            "loan_id",
            "reversal_of_id",
            "reversal_transaction_id",
            "outstanding_amount",
            "session_id",
            "register_code",
            "cash_transaction_id",
            "cash_operation",
            "journal_entry_id",
            "journal_number",
            "business_date",
            "notes",
            "created_by_id",
            "created_by",
            "created_at",
        )

        read_only_fields = fields
