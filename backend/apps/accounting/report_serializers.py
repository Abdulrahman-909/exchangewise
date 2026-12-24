from rest_framework import serializers


class ReportMoneyField(serializers.DecimalField):

    def __init__(self, **kwargs):

        super().__init__(
            max_digits=50,
            decimal_places=6,
            coerce_to_string=True,
            **kwargs,
        )


class ReportQuerySerializer(serializers.Serializer):

    currency_code = serializers.RegexField(
        regex=r"\A[A-Z]{3}\Z",
        required=False,
        trim_whitespace=False,
    )

    include_empty = serializers.BooleanField(
        required=False,
        default=False,
    )

    def to_internal_value(self, data):

        unknown_fields = set(data.keys()) - set(
            self.fields.keys()
        )

        if unknown_fields:

            raise serializers.ValidationError({
                field: "Unknown report parameter."
                for field in sorted(unknown_fields)
            })

        if hasattr(data, "getlist"):

            repeated = [
                field
                for field in data.keys()
                if len(data.getlist(field)) != 1
            ]

            if repeated:

                raise serializers.ValidationError({
                    field: "Repeated parameters are not allowed."
                    for field in repeated
                })

        return super().to_internal_value(data)


class AsOfReportQuerySerializer(
    ReportQuerySerializer
):

    as_of = serializers.DateField(
        required=False,
    )


class ProfitLossQuerySerializer(
    ReportQuerySerializer
):

    date_from = serializers.DateField()

    date_to = serializers.DateField(
        required=False,
    )

    def validate(self, attrs):

        date_from = attrs["date_from"]

        date_to = attrs.get("date_to")

        if (
            date_to is not None
            and date_from > date_to
        ):

            raise serializers.ValidationError({
                "date_to":
                    "End date cannot precede start date.",
            })

        return attrs


class DailyReportQuerySerializer(
    ReportQuerySerializer
):

    report_date = serializers.DateField(
        required=False,
    )


class ReportAccountSerializer(
    serializers.Serializer
):

    account_id = serializers.IntegerField()

    account_code = serializers.CharField()

    account_name = serializers.CharField()

    account_type = serializers.CharField()


class CurrencyReportSerializer(
    serializers.Serializer
):

    currency = serializers.CharField()

    currency_name = serializers.CharField()

    currency_is_active = serializers.BooleanField()

    decimal_places = serializers.IntegerField()


class FinancialReportSerializer(
    serializers.Serializer
):

    report_type = serializers.CharField()

    currency_code = serializers.CharField(
        allow_null=True,
    )

    include_empty = serializers.BooleanField()

    currency_count = serializers.IntegerField()


# Trial Balance


class TrialBalanceAccountSerializer(
    ReportAccountSerializer
):

    normal_balance = serializers.CharField()

    total_debit = ReportMoneyField()

    total_credit = ReportMoneyField()

    debit_balance = ReportMoneyField()

    credit_balance = ReportMoneyField()


class TrialBalanceCurrencySerializer(
    CurrencyReportSerializer
):

    accounts = TrialBalanceAccountSerializer(
        many=True,
    )

    account_count = serializers.IntegerField()

    total_posted_debit = ReportMoneyField()

    total_posted_credit = ReportMoneyField()

    total_debit_balance = ReportMoneyField()

    total_credit_balance = ReportMoneyField()

    difference = ReportMoneyField()

    is_balanced = serializers.BooleanField()


class TrialBalanceReportSerializer(
    FinancialReportSerializer
):

    as_of = serializers.DateField()

    is_balanced = serializers.BooleanField()

    currencies = TrialBalanceCurrencySerializer(
        many=True,
    )


# Profit and Loss


class ProfitLossAccountSerializer(
    ReportAccountSerializer
):

    is_active = serializers.BooleanField()

    total_debit = ReportMoneyField()

    total_credit = ReportMoneyField()

    amount = ReportMoneyField()


class ProfitLossCurrencySerializer(
    CurrencyReportSerializer
):

    revenue_accounts = ProfitLossAccountSerializer(
        many=True,
    )

    expense_accounts = ProfitLossAccountSerializer(
        many=True,
    )

    revenue_account_count = serializers.IntegerField()

    expense_account_count = serializers.IntegerField()

    total_revenue = ReportMoneyField()

    total_expenses = ReportMoneyField()

    net_profit = ReportMoneyField()

    result = serializers.ChoiceField(
        choices=[
            "profit",
            "loss",
            "break_even",
        ],
    )


class ProfitLossReportSerializer(
    FinancialReportSerializer
):

    date_from = serializers.DateField()

    date_to = serializers.DateField()

    currencies = ProfitLossCurrencySerializer(
        many=True,
    )


# Balance Sheet


class BalanceSheetAccountSerializer(
    ReportAccountSerializer
):

    normal_balance = serializers.CharField()

    amount = ReportMoneyField()


class BalanceSheetCurrencySerializer(
    CurrencyReportSerializer
):

    asset_accounts = BalanceSheetAccountSerializer(
        many=True,
    )

    liability_accounts = BalanceSheetAccountSerializer(
        many=True,
    )

    equity_accounts = BalanceSheetAccountSerializer(
        many=True,
    )

    asset_account_count = serializers.IntegerField()

    liability_account_count = serializers.IntegerField()

    equity_account_count = serializers.IntegerField()

    total_assets = ReportMoneyField()

    total_liabilities = ReportMoneyField()

    recorded_equity = ReportMoneyField()

    accumulated_revenue = ReportMoneyField()

    accumulated_expenses = ReportMoneyField()

    unclosed_earnings = ReportMoneyField()

    total_equity = ReportMoneyField()

    total_liabilities_and_equity = ReportMoneyField()

    difference = ReportMoneyField()

    is_balanced = serializers.BooleanField()


class BalanceSheetReportSerializer(
    FinancialReportSerializer
):

    as_of = serializers.DateField()

    is_balanced = serializers.BooleanField()

    currencies = BalanceSheetCurrencySerializer(
        many=True,
    )


# Daily Financial Report


class DailyReportAccountSerializer(
    ReportAccountSerializer
):

    normal_balance = serializers.CharField()

    is_active = serializers.BooleanField()

    is_cash = serializers.BooleanField()

    opening_balance = ReportMoneyField()

    total_debit = ReportMoneyField()

    total_credit = ReportMoneyField()

    net_movement = ReportMoneyField()

    closing_balance = ReportMoneyField()


class DailyReportCurrencySerializer(
    CurrencyReportSerializer
):

    accounts = DailyReportAccountSerializer(
        many=True,
    )

    account_count = serializers.IntegerField()

    movement_account_count = serializers.IntegerField()

    opening_cash = ReportMoneyField()

    cash_debit = ReportMoneyField()

    cash_credit = ReportMoneyField()

    net_cash_movement = ReportMoneyField()

    closing_cash = ReportMoneyField()

    total_revenue = ReportMoneyField()

    total_expenses = ReportMoneyField()

    net_profit = ReportMoneyField()

    total_debit = ReportMoneyField()

    total_credit = ReportMoneyField()

    difference = ReportMoneyField()

    is_balanced = serializers.BooleanField()


class DailyFinancialReportSerializer(
    FinancialReportSerializer
):

    report_date = serializers.DateField()

    is_balanced = serializers.BooleanField()

    currencies = DailyReportCurrencySerializer(
        many=True,
    )
