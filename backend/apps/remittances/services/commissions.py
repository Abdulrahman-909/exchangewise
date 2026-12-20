from decimal import Decimal, ROUND_HALF_UP, localcontext

from apps.accounting.services.validators import validate_amount
from apps.accounting.services.exceptions import AccountingError

from apps.remittances.models import CommissionRule

from .exceptions import (
    RemittanceValidationError,
    RemittanceConflictError,
    CommissionRuleNotFoundError,
)


ZERO = Decimal("0")


def validate_money(value, currency):

    try:
        return validate_amount(value, currency)

    except AccountingError as exc:
        raise RemittanceValidationError(str(exc)) from exc


def find_commission_rule(*, currency, direction, amount):

    from django.db.models import Q

    rules = list(
        CommissionRule.objects.filter(
            currency=currency,
            direction=direction,
            is_active=True,
            minimum_amount__lte=amount,
        ).filter(
            Q(maximum_amount__isnull=True)
            | Q(maximum_amount__gt=amount)
        ).order_by("pk")[:2]
    )

    if not rules:
        raise CommissionRuleNotFoundError(
            "No commission rule configured for this amount."
        )

    if len(rules) > 1:
        raise RemittanceConflictError(
            "Overlapping commission rules detected."
        )

    return rules[0]


def calculate_commission(
    *,
    currency,
    direction,
    amount,
    commission_method="added",
    commission_mode="automatic",
    manual_commission=None,
    sender_discount=ZERO,
):

    if direction not in {"incoming", "outgoing"}:
        raise RemittanceValidationError(
            "Invalid remittance direction."
        )

    if commission_method not in {"added", "deducted"}:
        raise RemittanceValidationError(
            "Invalid commission method."
        )

    amount = validate_money(amount, currency)

    if amount <= ZERO:
        raise RemittanceValidationError(
            "Remittance amount must be positive."
        )

    rule = None

    if commission_mode == "automatic":

        if manual_commission is not None:
            raise RemittanceValidationError(
                "Manual commission is not allowed in automatic mode."
            )

        rule = find_commission_rule(
            currency=currency,
            direction=direction,
            amount=amount,
        )

        standard = validate_money(
            rule.commission_amount,
            currency,
        )

    elif commission_mode == "manual":

        if manual_commission is None:
            raise RemittanceValidationError(
                "Manual commission is required."
            )

        standard = validate_money(
            manual_commission,
            currency,
        )

    else:
        raise RemittanceValidationError(
            "Invalid commission mode."
        )

    discount = validate_money(
        sender_discount,
        currency,
    )

    quantum = Decimal("1").scaleb(
        -currency.decimal_places
    )

    with localcontext() as context:

        context.prec = 50

        receiver_share = (
            standard / Decimal("2")
        ).quantize(
            quantum,
            rounding=ROUND_HALF_UP,
        )

        standard_sender_share = (
            standard - receiver_share
        )

        if discount > standard_sender_share:
            raise RemittanceValidationError(
                "Discount cannot exceed the sender's share."
            )

        sender_share = (
            standard_sender_share - discount
        )

        total = sender_share + receiver_share

        if commission_method == "added":

            customer_amount = amount + total
            payout_amount = amount

        else:

            customer_amount = amount
            payout_amount = amount - total

        if payout_amount <= ZERO:
            raise RemittanceValidationError(
                "Payout amount must be positive."
            )

        customer_amount = validate_money(
            customer_amount,
            currency,
        )

        payout_amount = validate_money(
            payout_amount,
            currency,
        )

    return {
        "commission_rule": rule,
        "commission_mode": commission_mode,
        "commission_method": commission_method,
        "amount": amount,
        "standard_commission": standard,
        "sender_commission": sender_share,
        "receiver_commission": receiver_share,
        "commission_discount": discount,
        "total_commission": total,
        "customer_amount": customer_amount,
        "payout_amount": payout_amount,
    }
