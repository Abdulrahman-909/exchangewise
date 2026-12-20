from django.db import transaction
from django.db.models import Q

from apps.currencies.models import Currency
from apps.remittances.models import CommissionRule

from .transactions import _lock_user, _positive_id
from .commissions import validate_money
from .exceptions import (
    RemittanceValidationError,
    RemittanceNotFoundError,
    RemittanceConflictError,
)


@transaction.atomic
def create_commission_rule(
    *,
    user,
    currency_id,
    direction,
    minimum_amount,
    maximum_amount=None,
    commission_amount,
):

    user = _lock_user(user)

    currency = (
        Currency.objects.select_for_update()
        .filter(pk=_positive_id(currency_id))
        .first()
    )

    if currency is None:
        raise RemittanceNotFoundError(
            "Currency does not exist."
        )

    if not currency.is_active:
        raise RemittanceValidationError(
            "Currency is inactive."
        )

    if direction not in {"incoming", "outgoing"}:
        raise RemittanceValidationError(
            "Invalid remittance direction."
        )

    minimum_amount = validate_money(
        minimum_amount,
        currency,
    )

    commission_amount = validate_money(
        commission_amount,
        currency,
    )

    if maximum_amount is not None:

        maximum_amount = validate_money(
            maximum_amount,
            currency,
        )

        if maximum_amount <= minimum_amount:
            raise RemittanceValidationError(
                "Maximum amount must exceed minimum amount."
            )

    overlap = CommissionRule.objects.filter(
        currency=currency,
        direction=direction,
        is_active=True,
    ).filter(
        Q(maximum_amount__isnull=True)
        | Q(maximum_amount__gt=minimum_amount)
    )

    if maximum_amount is not None:

        overlap = overlap.filter(
            minimum_amount__lt=maximum_amount,
        )

    if overlap.exists():
        raise RemittanceConflictError(
            "An active commission rule overlaps this amount range."
        )

    return CommissionRule.objects.create(
        currency=currency,
        direction=direction,
        minimum_amount=minimum_amount,
        maximum_amount=maximum_amount,
        commission_amount=commission_amount,
        is_active=True,
        created_by=user,
    )


@transaction.atomic
def deactivate_commission_rule(
    *,
    user,
    rule_id,
):

    _lock_user(user)

    snapshot = CommissionRule.objects.filter(
        pk=_positive_id(rule_id),
    ).first()

    if snapshot is None:
        raise RemittanceNotFoundError(
            "Commission rule does not exist."
        )

    Currency.objects.select_for_update().get(
        pk=snapshot.currency_id,
    )

    rule = CommissionRule.objects.select_for_update().get(
        pk=snapshot.pk,
    )

    if rule.is_active:

        rule.is_active = False

        rule.save(
            update_fields=["is_active", "updated_at"],
        )

    return rule
