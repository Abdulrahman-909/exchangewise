from decimal import Decimal, ROUND_HALF_UP, localcontext


class ExchangeCalculationError(ValueError):
    pass


def calculate_quote_amount(
    *,
    base_amount: Decimal,
    applied_rate: Decimal,
    unit_quantity: int,
    base_decimal_places: int,
    quote_decimal_places: int,
) -> Decimal:

    for value in (base_amount, applied_rate):
        if not isinstance(value, Decimal):
            raise ExchangeCalculationError(
                "Amounts and rates must be Decimal values."
            )

        if not value.is_finite() or value <= 0:
            raise ExchangeCalculationError(
                "Amounts and rates must be positive and finite."
            )

    if type(unit_quantity) is not int or unit_quantity <= 0:
        raise ExchangeCalculationError(
            "Unit quantity must be a positive integer."
        )

    for scale in (base_decimal_places, quote_decimal_places):
        if type(scale) is not int or not 0 <= scale <= 6:
            raise ExchangeCalculationError(
                "Invalid currency decimal places."
            )

    if base_amount >= Decimal("1000000000000000000"):
        raise ExchangeCalculationError(
            "Base amount exceeds the supported limit."
        )

    if applied_rate >= Decimal("1000000000000"):
        raise ExchangeCalculationError(
            "Exchange rate exceeds the supported limit."
        )

    with localcontext() as context:
        context.prec = 80

        base_quantum = Decimal(1).scaleb(
            -base_decimal_places
        )

        quote_quantum = Decimal(1).scaleb(
            -quote_decimal_places
        )

        if base_amount != base_amount.quantize(base_quantum):
            raise ExchangeCalculationError(
                "Base amount exceeds currency precision."
            )

        if applied_rate != applied_rate.quantize(
            Decimal("0.00000001")
        ):
            raise ExchangeCalculationError(
                "Exchange rate exceeds supported precision."
            )

        quote_amount = (
            base_amount
            * applied_rate
            / Decimal(unit_quantity)
        ).quantize(
            quote_quantum,
            rounding=ROUND_HALF_UP,
        )

        if quote_amount <= 0:
            raise ExchangeCalculationError(
                "Calculated quote amount must be positive."
            )

        if quote_amount >= Decimal("1000000000000000000"):
            raise ExchangeCalculationError(
                "Quote amount exceeds the supported limit."
            )

        return quote_amount
