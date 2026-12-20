from collections.abc import Mapping
from decimal import Decimal

from rest_framework import serializers

from apps.remittances.models import (
    Remittance,
    RemittancePayment,
    RemittanceEvent,
    CommissionRule,
)


class StrictSerializer(serializers.Serializer):

    def to_internal_value(self, data):

        if not isinstance(data, Mapping):
            raise serializers.ValidationError(
                "An object is required."
            )

        unknown = set(data) - set(self.fields)

        if unknown:
            raise serializers.ValidationError({
                key: ["Unknown field."]
                for key in sorted(unknown)
            })

        if hasattr(data, "getlist"):

            repeated = [
                key for key in data
                if len(data.getlist(key)) != 1
            ]

            if repeated:
                raise serializers.ValidationError({
                    key: ["Repeated parameter."]
                    for key in repeated
                })

        return super().to_internal_value(data)


class MoneyField(serializers.DecimalField):

    def __init__(self, **kwargs):

        super().__init__(
            max_digits=24,
            decimal_places=6,
            min_value=Decimal("0"),
            **kwargs,
        )

    def to_internal_value(self, data):

        if not isinstance(data, str):
            raise serializers.ValidationError(
                "Money must be supplied as a decimal string."
            )

        return super().to_internal_value(data)


class CommissionPreviewSerializer(StrictSerializer):

    partner_account_id = serializers.IntegerField(min_value=1)

    direction = serializers.ChoiceField(
        choices=["incoming", "outgoing"],
    )

    amount = MoneyField()

    commission_method = serializers.ChoiceField(
        choices=["added", "deducted"],
        default="added",
    )

    commission_mode = serializers.ChoiceField(
        choices=["automatic", "manual"],
        default="automatic",
    )

    manual_commission = MoneyField(
        required=False,
        allow_null=True,
        default=None,
    )

    sender_discount = MoneyField(
        required=False,
        default=Decimal("0"),
    )


class RemittanceCreateSerializer(CommissionPreviewSerializer):

    reference = serializers.UUIDField()

    session_id = serializers.IntegerField(
        min_value=1,
        required=False,
        allow_null=True,
        default=None,
    )

    sender_name = serializers.CharField(max_length=150)

    receiver_name = serializers.CharField(max_length=150)

    sender_phone = serializers.CharField(
        max_length=30,
        allow_blank=True,
        default="",
        required=False,
    )

    receiver_phone = serializers.CharField(
        max_length=30,
        allow_blank=True,
        default="",
        required=False,
    )

    external_reference = serializers.CharField(
        max_length=100,
        allow_blank=True,
        default="",
        required=False,
    )

    commission_reason = serializers.CharField(
        max_length=1000,
        allow_blank=True,
        default="",
        required=False,
    )

    notes = serializers.CharField(
        max_length=1000,
        allow_blank=True,
        default="",
        required=False,
    )


class RemittancePayoutSerializer(StrictSerializer):

    reference = serializers.UUIDField()

    session_id = serializers.IntegerField(min_value=1)

    notes = serializers.CharField(
        max_length=1000,
        allow_blank=True,
        default="",
        required=False,
    )


class RemittanceConfirmSerializer(StrictSerializer):

    confirmation = serializers.CharField(
        max_length=1000,
    )


class RemittanceCancelSerializer(StrictSerializer):

    reference = serializers.UUIDField()

    reason = serializers.CharField(
        max_length=1000,
    )

    session_id = serializers.IntegerField(
        min_value=1,
        allow_null=True,
        required=False,
        default=None,
    )

    partner_unpaid_confirmed = serializers.BooleanField(
        default=False,
    )


class PaginationSerializer(StrictSerializer):

    page = serializers.IntegerField(
        min_value=1,
        default=1,
    )

    page_size = serializers.IntegerField(
        min_value=1,
        max_value=100,
        default=25,
    )


class RemittanceFilterSerializer(PaginationSerializer):

    direction = serializers.ChoiceField(
        choices=["incoming", "outgoing"],
        required=False,
    )

    status = serializers.ChoiceField(
        choices=["pending", "paid", "cancelled"],
        required=False,
    )

    partner_id = serializers.IntegerField(
        min_value=1,
        required=False,
    )

    currency_id = serializers.IntegerField(
        min_value=1,
        required=False,
    )

    number = serializers.IntegerField(
        min_value=1,
        max_value=9223372036854775807,
        required=False,
    )

    reference = serializers.UUIDField(required=False)

    external_reference = serializers.CharField(
        max_length=100,
        required=False,
    )

    search = serializers.CharField(
        max_length=100,
        required=False,
    )

    date_from = serializers.DateField(required=False)
    date_to = serializers.DateField(required=False)

    def validate(self, attrs):

        start = attrs.get("date_from")
        end = attrs.get("date_to")

        if start and end and start > end:
            raise serializers.ValidationError(
                "Invalid date range."
            )

        return attrs


class CommissionRuleFilterSerializer(PaginationSerializer):

    currency_id = serializers.IntegerField(
        min_value=1,
        required=False,
    )

    direction = serializers.ChoiceField(
        choices=["incoming", "outgoing"],
        required=False,
    )

    is_active = serializers.BooleanField(required=False)


class CommissionRuleCreateSerializer(StrictSerializer):

    currency_id = serializers.IntegerField(min_value=1)

    direction = serializers.ChoiceField(
        choices=["incoming", "outgoing"],
    )

    minimum_amount = MoneyField()

    maximum_amount = MoneyField(
        allow_null=True,
        required=False,
        default=None,
    )

    commission_amount = MoneyField()


class EmptySerializer(StrictSerializer):

    pass


class CommissionRuleResponseSerializer(
    serializers.ModelSerializer,
):

    currency_code = serializers.CharField(
        source="currency.code",
        read_only=True,
    )

    currency_id = serializers.IntegerField(read_only=True)

    created_by_username = serializers.CharField(
        source="created_by.username",
        read_only=True,
    )

    class Meta:

        model = CommissionRule

        fields = [
            "id",
            "currency_id",
            "currency_code",
            "direction",
            "minimum_amount",
            "maximum_amount",
            "commission_amount",
            "is_active",
            "created_by_username",
            "created_at",
            "updated_at",
        ]

        read_only_fields = fields


class RemittancePaymentResponseSerializer(
    serializers.ModelSerializer,
):

    journal_number = serializers.CharField(
        source="journal_entry.entry_number",
        read_only=True,
    )

    allocation_journal_number = serializers.CharField(
        source="allocation_journal.entry_number",
        read_only=True,
        allow_null=True,
        default=None,
    )

    operator = serializers.CharField(
        source="created_by.username",
        read_only=True,
    )

    class Meta:

        model = RemittancePayment

        fields = [
            "id",
            "reference",
            "operation",
            "amount",
            "session_id",
            "cash_transaction_id",
            "journal_entry_id",
            "journal_number",
            "allocation_journal_id",
            "allocation_journal_number",
            "business_date",
            "operator",
            "notes",
            "created_at",
        ]

        read_only_fields = fields


class RemittanceEventResponseSerializer(
    serializers.ModelSerializer,
):

    operator = serializers.CharField(
        source="performed_by.username",
        read_only=True,
    )

    class Meta:

        model = RemittanceEvent

        fields = [
            "id",
            "event_type",
            "previous_status",
            "new_status",
            "operator",
            "description",
            "performed_at",
        ]

        read_only_fields = fields


class RemittanceResponseSerializer(
    serializers.ModelSerializer,
):

    number = serializers.CharField(read_only=True)

    partner_code = serializers.CharField(
        source="partner.code",
        read_only=True,
    )

    partner_name = serializers.CharField(
        source="partner.name",
        read_only=True,
    )

    currency_code = serializers.CharField(
        source="currency.code",
        read_only=True,
    )

    operator = serializers.CharField(
        source="created_by.username",
        read_only=True,
    )

    class Meta:

        model = Remittance

        fields = [
            "id",
            "reference",
            "number",
            "external_reference",
            "partner_id",
            "partner_account_id",
            "partner_code",
            "partner_name",
            "currency_id",
            "currency_code",
            "direction",
            "status",
            "sender_name",
            "receiver_name",
            "amount",
            "commission_rule_id",
            "commission_mode",
            "commission_method",
            "standard_commission",
            "sender_commission",
            "receiver_commission",
            "commission_discount",
            "total_commission",
            "customer_amount",
            "payout_amount",
            "business_date",
            "operator",
            "created_at",
        ]

        read_only_fields = fields


class RemittanceDetailSerializer(RemittanceResponseSerializer):

    payments = RemittancePaymentResponseSerializer(
        many=True,
        read_only=True,
    )

    events = RemittanceEventResponseSerializer(
        many=True,
        read_only=True,
    )

    class Meta(RemittanceResponseSerializer.Meta):

        fields = RemittanceResponseSerializer.Meta.fields + [
            "sender_phone",
            "receiver_phone",
            "commission_reason",
            "commission_authorized_by_id",
            "notes",
            "payments",
            "events",
            "updated_at",
        ]

        read_only_fields = fields
