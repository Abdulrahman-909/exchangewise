from decimal import Decimal
from uuid import uuid5

from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone

from apps.accounting.models import Account
from apps.currencies.models import Currency, ExchangeRate
from apps.exchange.models import ExchangeTransaction
from apps.treasury.models import CashSession, CashRegisterAccount
from apps.treasury.services.transactions import (
    cash_in,
    cash_out,
    validate_transaction_reference,
)
from apps.treasury.services.idempotency import (
    lock_transaction_reference,
    find_existing_transaction,
)
from apps.treasury.services.locking import (
    lock_cash_sessions,
    lock_register_accounts,
    lock_ledger_accounts,
)

from .calculations import calculate_quote_amount


class ExchangeError(ValueError):
    pass


class ExchangePermissionError(ExchangeError):
    pass


class ExchangeConflictError(ExchangeError):
    pass


def get_clearing_account(currency):

    account = Account.objects.filter(
        code=f"1400-{currency.code}",
        parent__code="1400",
        currency=currency,
        account_type="asset",
        is_system=True,
        is_active=True,
        is_postable=True,
    ).first()

    if account is None:
        raise ExchangeError(
            "Required FX clearing account is unavailable."
        )

    return account


@transaction.atomic
def execute_exchange(
    *,
    user,
    reference,
    transaction_type,
    session_id,
    exchange_rate_id,
    base_amount,
    notes="",
):

    if not getattr(user, "is_authenticated", False):
        raise ExchangePermissionError(
            "Authentication is required."
        )

    user = (
        get_user_model().objects
        .select_for_update()
        .filter(pk=user.pk)
        .first()
    )

    if (
        user is None
        or not user.is_active
        or user.role not in {"owner", "manager"}
    ):
        raise ExchangePermissionError(
            "Exchange permission denied."
        )

    reference = validate_transaction_reference(reference)

    if transaction_type not in {"buy", "sell"}:
        raise ExchangeError("Invalid exchange type.")

    for value in (session_id, exchange_rate_id):
        if type(value) is not int or value <= 0:
            raise ExchangeError("Invalid record ID.")

    if (
        not isinstance(base_amount, Decimal)
        or not base_amount.is_finite()
        or base_amount <= 0
    ):
        raise ExchangeError("Invalid base amount.")

    if not isinstance(notes, str):
        raise ExchangeError("Invalid notes.")

    notes = notes.strip()

    if len(notes) > 1000 or "\x00" in notes:
        raise ExchangeError("Invalid notes.")

    incoming_reference = uuid5(reference, "exchange-in")
    outgoing_reference = uuid5(reference, "exchange-out")

    for lock_reference in sorted(
        {reference, incoming_reference, outgoing_reference},
        key=str,
    ):
        lock_transaction_reference(lock_reference)

    existing = ExchangeTransaction.objects.filter(
        reference=reference,
    ).first()

    if existing is not None:

        if (
            existing.created_by_id != user.pk
            or existing.transaction_type != transaction_type
            or existing.session_id != session_id
            or existing.exchange_rate_id != exchange_rate_id
            or existing.base_amount != base_amount
            or existing.notes != notes
        ):
            raise ExchangeConflictError(
                "Reference already exists with different details."
            )

        return existing

    for movement_reference in (
        incoming_reference,
        outgoing_reference,
    ):
        if find_existing_transaction(movement_reference):
            raise ExchangeConflictError(
                "Exchange movement reference already exists."
            )

    session = lock_cash_sessions(
        session_ids=[session_id],
    )[session_id]

    if (
        session.status != CashSession.Status.OPEN
        or session.business_date != timezone.localdate()
    ):
        raise ExchangeConflictError(
            "An open session for today is required."
        )

    rate = ExchangeRate.objects.filter(
        pk=exchange_rate_id,
    ).first()

    if rate is None:
        raise ExchangeError("Exchange rate does not exist.")

    now = timezone.now()

    if rate.effective_at > now:
        raise ExchangeError("Future exchange rate.")

    if rate.base_currency_id == rate.quote_currency_id:
        raise ExchangeError("Currencies must be different.")

    mappings = list(
        CashRegisterAccount.objects.filter(
            register_id=session.register_id,
            currency_id__in=[
                rate.base_currency_id,
                rate.quote_currency_id,
            ],
            is_active=True,
        )
    )

    if len(mappings) != 2:
        raise ExchangeError(
            "The register requires both currency accounts."
        )

    locked_mappings = lock_register_accounts(
        register_account_ids=[item.pk for item in mappings],
    )

    mapping_by_currency = {
        item.currency_id: item
        for item in locked_mappings.values()
    }

    base_clearing = get_clearing_account(rate.base_currency)
    quote_clearing = get_clearing_account(rate.quote_currency)

    lock_ledger_accounts(
        account_ids=[
            *[item.account_id for item in locked_mappings.values()],
            base_clearing.pk,
            quote_clearing.pk,
        ],
    )

    currencies = {
        item.pk: item
        for item in Currency.objects.select_for_update()
        .filter(pk__in=[
            rate.base_currency_id,
            rate.quote_currency_id,
        ])
        .order_by("pk")
    }

    base_currency = currencies[rate.base_currency_id]
    quote_currency = currencies[rate.quote_currency_id]

    if not base_currency.is_active or not quote_currency.is_active:
        raise ExchangeError("Both currencies must be active.")

    rate = ExchangeRate.objects.select_for_update().get(
        pk=exchange_rate_id,
    )

    if (
        rate.base_currency_id != base_currency.pk
        or rate.quote_currency_id != quote_currency.pk
    ):
        raise ExchangeConflictError("Exchange rate changed.")

    latest_rate = ExchangeRate.objects.filter(
        base_currency=base_currency,
        quote_currency=quote_currency,
        effective_at__lte=timezone.now(),
    ).order_by("-effective_at", "-pk").first()

    if latest_rate is None or latest_rate.pk != rate.pk:
        raise ExchangeConflictError(
            "Exchange rate changed. Refresh and try again."
        )

    base_clearing = get_clearing_account(base_currency)
    quote_clearing = get_clearing_account(quote_currency)

    applied_rate = (
        rate.buy_rate
        if transaction_type == "buy"
        else rate.sell_rate
    )

    quote_amount = calculate_quote_amount(
        base_amount=base_amount,
        applied_rate=applied_rate,
        unit_quantity=rate.unit_quantity,
        base_decimal_places=base_currency.decimal_places,
        quote_decimal_places=quote_currency.decimal_places,
    )

    base_mapping = mapping_by_currency[base_currency.pk]
    quote_mapping = mapping_by_currency[quote_currency.pk]

    if transaction_type == "buy":
        incoming_mapping = base_mapping
        outgoing_mapping = quote_mapping
        incoming_amount = base_amount
        outgoing_amount = quote_amount
        incoming_clearing = base_clearing
        outgoing_clearing = quote_clearing
    else:
        incoming_mapping = quote_mapping
        outgoing_mapping = base_mapping
        incoming_amount = quote_amount
        outgoing_amount = base_amount
        incoming_clearing = quote_clearing
        outgoing_clearing = base_clearing

    description = (
        f"FX {transaction_type.upper()} "
        f"{base_currency.code}/{quote_currency.code} "
        f"[{reference}]"
    )

    incoming = cash_in(
        user=user,
        reference=incoming_reference,
        session_id=session.pk,
        register_account_id=incoming_mapping.pk,
        counterpart_account_id=incoming_clearing.pk,
        amount=incoming_amount,
        description=description,
    )

    outgoing = cash_out(
        user=user,
        reference=outgoing_reference,
        session_id=session.pk,
        register_account_id=outgoing_mapping.pk,
        counterpart_account_id=outgoing_clearing.pk,
        amount=outgoing_amount,
        description=description,
    )

    return ExchangeTransaction.objects.create(
        reference=reference,
        transaction_type=transaction_type,
        session=session,
        exchange_rate=rate,
        base_currency=base_currency,
        quote_currency=quote_currency,
        base_amount=base_amount,
        quote_amount=quote_amount,
        applied_rate=applied_rate,
        unit_quantity=rate.unit_quantity,
        incoming_movement=incoming,
        outgoing_movement=outgoing,
        business_date=session.business_date,
        created_by=user,
        notes=notes,
    )
