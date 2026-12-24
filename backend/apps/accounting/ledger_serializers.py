from rest_framework import serializers


class LedgerStatementQuerySerializer(
    serializers.Serializer
):

    date_from = serializers.DateField(
        required=False,
    )

    date_to = serializers.DateField(
        required=False,
    )

    page = serializers.IntegerField(
        min_value=1,
        max_value=1000000000,
        default=1,
        required=False,
    )

    page_size = serializers.IntegerField(
        min_value=1,
        max_value=100,
        default=25,
        required=False,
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

                "date_to":
                    "End date cannot precede start date.",
            })

        return attrs


class LedgerStatementLineSerializer(
    serializers.Serializer
):

    id = serializers.IntegerField()

    line_number = serializers.IntegerField()

    journal_id = serializers.IntegerField()

    journal_number = serializers.CharField()

    entry_date = serializers.DateField()

    source_type = serializers.CharField()

    source_reference = serializers.CharField(
        allow_blank=True,
    )

    journal_status = serializers.CharField()

    reversal_of_id = serializers.IntegerField(
        allow_null=True,
    )

    description = serializers.CharField(
        allow_blank=True,
    )

    debit = serializers.DecimalField(
        max_digits=24,
        decimal_places=6,
        coerce_to_string=True,
    )

    credit = serializers.DecimalField(
        max_digits=24,
        decimal_places=6,
        coerce_to_string=True,
    )

    running_balance = serializers.DecimalField(
        max_digits=50,
        decimal_places=6,
        coerce_to_string=True,
    )


class LedgerStatementSerializer(
    serializers.Serializer
):

    account_id = serializers.IntegerField()

    account_code = serializers.CharField()

    account_name = serializers.CharField()

    account_type = serializers.CharField()

    currency = serializers.CharField()

    normal_balance = serializers.CharField()

    date_from = serializers.DateField(
        allow_null=True,
    )

    date_to = serializers.DateField(
        allow_null=True,
    )

    opening_debit = serializers.DecimalField(
        max_digits=50,
        decimal_places=6,
        coerce_to_string=True,
    )

    opening_credit = serializers.DecimalField(
        max_digits=50,
        decimal_places=6,
        coerce_to_string=True,
    )

    opening_balance = serializers.DecimalField(
        max_digits=50,
        decimal_places=6,
        coerce_to_string=True,
    )

    total_debit = serializers.DecimalField(
        max_digits=50,
        decimal_places=6,
        coerce_to_string=True,
    )

    total_credit = serializers.DecimalField(
        max_digits=50,
        decimal_places=6,
        coerce_to_string=True,
    )

    net_movement = serializers.DecimalField(
        max_digits=50,
        decimal_places=6,
        coerce_to_string=True,
    )

    closing_balance = serializers.DecimalField(
        max_digits=50,
        decimal_places=6,
        coerce_to_string=True,
    )

    count = serializers.IntegerField()

    page = serializers.IntegerField()

    page_size = serializers.IntegerField()

    total_pages = serializers.IntegerField()

    has_next = serializers.BooleanField()

    has_previous = serializers.BooleanField()

    results = LedgerStatementLineSerializer(
        many=True,
    )
