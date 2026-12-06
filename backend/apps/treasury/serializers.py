from rest_framework import serializers


class StrictSerializer(serializers.Serializer):

    def to_internal_value(self, data):

        if hasattr(data, "keys"):
            unknown = set(data.keys()) - set(self.fields)

            if unknown:
                raise serializers.ValidationError({
                    field: ["Unknown field."]
                    for field in sorted(unknown)
                })

        return super().to_internal_value(data)


class PositiveIDField(serializers.IntegerField):

    def __init__(self, **kwargs):

        kwargs.setdefault("min_value", 1)
        kwargs.setdefault("max_value", 9223372036854775807)

        super().__init__(**kwargs)

    def to_internal_value(self, data):

        if isinstance(data, (bool, float)):
            self.fail("invalid")

        return super().to_internal_value(data)


class FinancialAmountField(serializers.DecimalField):

    def to_internal_value(self, data):

        if not isinstance(data, str):
            raise serializers.ValidationError(
                "Financial amounts must be decimal strings."
            )

        return super().to_internal_value(data)


# Register configuration


class CashRegisterCreateSerializer(StrictSerializer):

    code = serializers.CharField(max_length=30)
    name_en = serializers.CharField(max_length=150)
    name_fa = serializers.CharField(max_length=150)

    description = serializers.CharField(
        required=False,
        allow_blank=True,
        default="",
    )


class CashRegisterUpdateSerializer(StrictSerializer):

    name_en = serializers.CharField(
        max_length=150,
        required=False,
    )

    name_fa = serializers.CharField(
        max_length=150,
        required=False,
    )

    description = serializers.CharField(
        required=False,
        allow_blank=True,
    )

    def validate(self, attrs):

        if not attrs:
            raise serializers.ValidationError(
                "At least one field must be provided."
            )

        return attrs


class RegisterAccountCreateSerializer(StrictSerializer):

    register_id = PositiveIDField()
    currency_id = PositiveIDField()
    account_id = PositiveIDField()


# Cash sessions


class CashSessionOpenSerializer(StrictSerializer):

    register_id = PositiveIDField()

    business_date = serializers.DateField(
        required=False,
    )

    notes = serializers.CharField(
        max_length=1000,
        required=False,
        allow_blank=True,
        default="",
    )


class CashSessionCloseSerializer(StrictSerializer):

    discrepancy_reason = serializers.CharField(
        max_length=1000,
        required=False,
        allow_blank=True,
        default="",
    )


# Cash movements


class CashMovementBaseSerializer(StrictSerializer):

    reference = serializers.UUIDField()

    amount = FinancialAmountField(
        max_digits=24,
        decimal_places=6,
        min_value=0,
    )

    description = serializers.CharField(
        max_length=1000,
    )

    def validate_amount(self, value):

        if value <= 0:
            raise serializers.ValidationError(
                "Amount must be greater than zero."
            )

        return value


class CashInSerializer(CashMovementBaseSerializer):

    session_id = PositiveIDField()
    register_account_id = PositiveIDField()
    counterpart_account_id = PositiveIDField()


class CashOutSerializer(CashMovementBaseSerializer):

    session_id = PositiveIDField()
    register_account_id = PositiveIDField()
    counterpart_account_id = PositiveIDField()


class CashTransferSerializer(CashMovementBaseSerializer):

    source_session_id = PositiveIDField()
    destination_session_id = PositiveIDField()

    source_register_account_id = PositiveIDField()
    destination_register_account_id = PositiveIDField()

    def validate(self, attrs):

        if attrs["source_session_id"] == attrs["destination_session_id"]:

            raise serializers.ValidationError({
                "destination_session_id": (
                    "Source and destination sessions must differ."
                ),
            })

        if (
            attrs["source_register_account_id"]
            == attrs["destination_register_account_id"]
        ):

            raise serializers.ValidationError({
                "destination_register_account_id": (
                    "Source and destination accounts must differ."
                ),
            })

        return attrs


# Cash counts


class CashCountCreateSerializer(StrictSerializer):

    session_id = PositiveIDField()
    register_account_id = PositiveIDField()

    counted_amount = FinancialAmountField(
        max_digits=50,
        decimal_places=6,
        min_value=0,
    )

    notes = serializers.CharField(
        max_length=1000,
        required=False,
        allow_blank=True,
        default="",
    )


# Query filters


class CashRegisterFilterSerializer(StrictSerializer):

    include_inactive = serializers.BooleanField(
        required=False,
        default=False,
    )


class RegisterAccountFilterSerializer(
    CashRegisterFilterSerializer
):

    register_id = PositiveIDField(required=False)
    currency_id = PositiveIDField(required=False)


class CashSessionFilterSerializer(StrictSerializer):

    register_id = PositiveIDField(required=False)

    status = serializers.ChoiceField(
        choices=("open", "closed"),
        required=False,
    )

    business_date = serializers.DateField(
        required=False,
    )


class CashCountFilterSerializer(StrictSerializer):

    session_id = PositiveIDField(required=False)
    register_id = PositiveIDField(required=False)
    register_account_id = PositiveIDField(required=False)
    currency_id = PositiveIDField(required=False)

    count_type = serializers.ChoiceField(
        choices=("opening", "closing"),
        required=False,
    )


class RegisterBalanceFilterSerializer(
    CashRegisterFilterSerializer
):

    as_of = serializers.DateField(required=False)


class AllRegisterBalancesFilterSerializer(
    RegisterBalanceFilterSerializer
):

    currency_id = PositiveIDField(required=False)


class RegisterAccountBalanceFilterSerializer(
    StrictSerializer
):

    as_of = serializers.DateField(required=False)


class SessionBalanceFilterSerializer(StrictSerializer):

    register_account_id = PositiveIDField()


class CashTransactionFilterSerializer(StrictSerializer):

    register_id = PositiveIDField(required=False)

    session_id = PositiveIDField(required=False)

    currency_id = PositiveIDField(required=False)

    transaction_type = serializers.ChoiceField(
        choices=("cash_in", "cash_out", "transfer"),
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

        if (
            date_from is not None
            and date_to is not None
            and date_from > date_to
        ):

            raise serializers.ValidationError({
                "date_to": (
                    "End date cannot precede start date."
                ),
            })

        return attrs
