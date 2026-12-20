from decimal import Decimal, InvalidOperation
from uuid import UUID, uuid5

from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone

from apps.accounting.models import Account, JournalEntry
from apps.accounting.services.posting import post_journal_entry
from apps.currencies.models import Currency
from apps.partners.models import Partner, PartnerAccount
from apps.treasury.models import (
    CashSession,
    CashRegisterAccount,
    CashTransaction,
)
from apps.treasury.services.transactions import cash_in, cash_out
from apps.treasury.services.idempotency import lock_transaction_reference
from apps.treasury.services.locking import lock_ledger_accounts

from apps.remittances.models import (
    Remittance,
    RemittancePayment,
    RemittanceEvent,
)

from .commissions import calculate_commission
from .numbering import next_remittance_number
from .exceptions import (
    RemittanceValidationError,
    RemittanceConflictError,
    RemittanceNotFoundError,
)


ZERO = Decimal("0")


def _lock_user(user):

    if not getattr(user, "is_authenticated", False):
        raise RemittanceValidationError(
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
        raise RemittanceValidationError(
            "Remittance operation requires management permission."
        )

    return user


def _positive_id(value):

    if type(value) is not int or value <= 0:
        raise RemittanceValidationError(
            "A valid positive record ID is required."
        )

    return value


def _text(value, max_length=1000, required=False):

    if not isinstance(value, str):
        raise RemittanceValidationError(
            "Invalid text value."
        )

    value = value.strip()

    if (
        len(value) > max_length
        or "\x00" in value
        or (required and not value)
    ):
        raise RemittanceValidationError(
            "Invalid text length or content."
        )

    return value


def _decimal(value):

    if isinstance(value, (bool, float)):
        raise RemittanceValidationError(
            "Float and boolean amounts are not allowed."
        )

    if not isinstance(value, (Decimal, str, int)):
        raise RemittanceValidationError(
            "Invalid amount type."
        )

    try:
        result = Decimal(value)

    except (InvalidOperation, ValueError, TypeError) as exc:
        raise RemittanceValidationError(
            "Invalid decimal amount."
        ) from exc

    if not result.is_finite() or result < ZERO:
        raise RemittanceValidationError(
            "Amount must be finite and nonnegative."
        )

    return result


def _lock_reference(reference):

    try:
        reference = UUID(str(reference))

    except (ValueError, TypeError, AttributeError) as exc:
        raise RemittanceValidationError(
            "A valid request UUID is required."
        ) from exc

    if reference.int == 0:
        raise RemittanceValidationError(
            "Empty request UUID is not allowed."
        )

    cash_reference = uuid5(
        reference,
        "remittance-cash",
    )

    for item in sorted(
        {reference, cash_reference},
        key=str,
    ):
        lock_transaction_reference(item)

    return reference, cash_reference


def _assert_unused_reference(reference, cash_reference):

    if RemittancePayment.objects.filter(
        reference=reference,
    ).exists():
        raise RemittanceConflictError(
            "Payment reference already exists."
        )

    if CashTransaction.objects.filter(
        reference=cash_reference,
    ).exists():
        raise RemittanceConflictError(
            "Cash movement reference already exists."
        )

    if JournalEntry.objects.filter(
        source_type="remittance",
        source_reference__in=[
            f"{reference}:primary",
            f"{reference}:allocation",
        ],
    ).exists():
        raise RemittanceConflictError(
            "Remittance journal reference already exists."
        )


def _system_account(currency, group, account_type):

    account = Account.objects.filter(
        code=f"{group}-{currency.code}",
        parent__code=group,
        currency_id=currency.pk,
        account_type=account_type,
        is_active=True,
        is_postable=True,
        is_system=True,
    ).first()

    if account is None:
        raise RemittanceValidationError(
            f"Required ledger account {group}-{currency.code} "
            "is unavailable."
        )

    return account


def _financial_context(mapping, session_id, groups):

    currency = mapping.currency

    session = None
    cash_mapping = None

    if session_id is not None:

        session = (
            CashSession.objects.select_for_update()
            .filter(pk=_positive_id(session_id))
            .first()
        )

        if session is None:
            raise RemittanceNotFoundError(
                "Cash session does not exist."
            )

        if (
            session.status != CashSession.Status.OPEN
            or session.business_date != timezone.localdate()
        ):
            raise RemittanceValidationError(
                "An open cash session for today is required."
            )

        cash_mapping = (
            CashRegisterAccount.objects
            .select_for_update()
            .filter(
                register_id=session.register_id,
                currency_id=currency.pk,
                is_active=True,
            )
            .first()
        )

        if cash_mapping is None:
            raise RemittanceValidationError(
                "The cash register has no configured "
                "account for this currency."
            )

    ledger = {
        group: _system_account(
            currency,
            group,
            account_type,
        )
        for group, account_type in groups.items()
    }

    account_ids = [
        mapping.receivable_account_id,
        mapping.payable_account_id,
        *[account.pk for account in ledger.values()],
    ]

    if cash_mapping is not None:
        account_ids.append(cash_mapping.account_id)

    lock_ledger_accounts(account_ids=account_ids)

    currency = Currency.objects.select_for_update().get(
        pk=currency.pk,
    )

    if not currency.is_active:
        raise RemittanceValidationError(
            "Currency is inactive."
        )

    return currency, session, cash_mapping, ledger


def _post(
    *,
    user,
    reference,
    suffix,
    business_date,
    description,
    lines,
):

    lines = [
        line for line in lines
        if line.get("debit", ZERO) > ZERO
        or line.get("credit", ZERO) > ZERO
    ]

    return post_journal_entry(
        user=user,
        source_type="remittance",
        source_reference=f"{reference}:{suffix}",
        entry_date=business_date,
        description=description,
        lines=lines,
    )


def _event(
    *,
    remittance,
    user,
    event_type,
    previous_status,
    new_status,
    description="",
):

    return RemittanceEvent.objects.create(
        remittance=remittance,
        performed_by=user,
        event_type=event_type,
        previous_status=previous_status,
        new_status=new_status,
        description=description,
    )


def _finish(remittance, user, status, event_type, notes):

    remittance.status = status

    remittance.save(
        update_fields=["status", "updated_at"],
    )

    _event(
        remittance=remittance,
        user=user,
        event_type=event_type,
        previous_status="pending",
        new_status=status,
        description=notes,
    )

    return remittance


def _lock_remittance(remittance_id):

    remittance = (
        Remittance.objects.select_for_update()
        .filter(pk=_positive_id(remittance_id))
        .first()
    )

    if remittance is None:
        raise RemittanceNotFoundError(
            "Remittance does not exist."
        )

    return remittance


def _require_pending(remittance):

    if remittance.status != "pending":
        raise RemittanceConflictError(
            "Remittance has already been finalized."
        )


def _terminal_retry(
    *,
    remittance,
    reference,
    user,
    operation,
    session_id,
    notes,
    final_status,
):

    existing = RemittancePayment.objects.filter(
        reference=reference,
    ).first()

    if existing is None:
        return False

    if (
        existing.remittance_id != remittance.pk
        or existing.operation != operation
        or existing.created_by_id != user.pk
        or existing.session_id != session_id
        or existing.notes != notes
        or remittance.status != final_status
    ):
        raise RemittanceConflictError(
            "Reference already exists with different details."
        )

    return True


@transaction.atomic
def register_remittance(
    *,
    user,
    reference,
    direction,
    partner_account_id,
    sender_name,
    receiver_name,
    amount,
    commission_method="added",
    commission_mode="automatic",
    manual_commission=None,
    sender_discount=ZERO,
    commission_reason="",
    sender_phone="",
    receiver_phone="",
    external_reference="",
    session_id=None,
    notes="",
):

    user = _lock_user(user)

    reference, cash_reference = _lock_reference(reference)

    if direction not in {"incoming", "outgoing"}:
        raise RemittanceValidationError(
            "Invalid remittance direction."
        )

    partner_account_id = _positive_id(partner_account_id)

    if direction == "outgoing":
        session_id = _positive_id(session_id)

    elif session_id is not None:
        raise RemittanceValidationError(
            "Incoming registration does not accept a cash session."
        )

    sender_name = _text(sender_name, 150, True)
    receiver_name = _text(receiver_name, 150, True)

    sender_phone = _text(sender_phone, 30)
    receiver_phone = _text(receiver_phone, 30)

    external_reference = _text(
        external_reference,
        100,
        required=(direction == "incoming"),
    )

    notes = _text(notes)
    commission_reason = _text(commission_reason)

    amount = _decimal(amount)
    sender_discount = _decimal(sender_discount)

    if amount <= ZERO:
        raise RemittanceValidationError(
            "Remittance amount must be positive."
        )

    if commission_method not in {"added", "deducted"}:
        raise RemittanceValidationError(
            "Invalid commission method."
        )

    if commission_mode not in {"automatic", "manual"}:
        raise RemittanceValidationError(
            "Invalid commission mode."
        )

    if commission_mode == "manual":

        if manual_commission is None:
            raise RemittanceValidationError(
                "Manual commission is required."
            )

        manual_commission = _decimal(manual_commission)

    elif manual_commission is not None:
        raise RemittanceValidationError(
            "Automatic mode cannot accept manual commission."
        )

    authorization_required = (
        commission_mode == "manual"
        or sender_discount > ZERO
    )

    if authorization_required and not commission_reason:
        raise RemittanceValidationError(
            "Manual commission or discount requires a reason."
        )

    existing = Remittance.objects.filter(
        reference=reference,
    ).first()

    if existing is not None:

        registration = existing.payments.filter(
            operation="registration",
        ).first()

        if (
            registration is None
            or registration.reference != reference
            or registration.session_id != session_id
            or existing.created_by_id != user.pk
            or existing.direction != direction
            or existing.partner_account_id != partner_account_id
            or existing.sender_name != sender_name
            or existing.receiver_name != receiver_name
            or existing.sender_phone != sender_phone
            or existing.receiver_phone != receiver_phone
            or existing.external_reference != external_reference
            or existing.amount != amount
            or existing.commission_mode != commission_mode
            or existing.commission_method != commission_method
            or existing.commission_discount != sender_discount
            or existing.commission_reason != commission_reason
            or existing.notes != notes
            or (
                commission_mode == "manual"
                and existing.standard_commission != manual_commission
            )
        ):
            raise RemittanceConflictError(
                "Reference already exists with different details."
            )

        return existing

    _assert_unused_reference(reference, cash_reference)

    mapping_snapshot = PartnerAccount.objects.filter(
        pk=partner_account_id,
    ).first()

    if mapping_snapshot is None:
        raise RemittanceNotFoundError(
            "Partner currency account does not exist."
        )

    partner = Partner.objects.select_for_update().get(
        pk=mapping_snapshot.partner_id,
    )

    mapping = PartnerAccount.objects.select_for_update().get(
        pk=partner_account_id,
    )

    if mapping.partner_id != partner.pk:
        raise RemittanceConflictError(
            "Partner account configuration changed."
        )

    if not partner.is_active or not mapping.is_active:
        raise RemittanceValidationError(
            "Partner and currency account must be active."
        )

    if external_reference and Remittance.objects.filter(
        partner_id=partner.pk,
        direction=direction,
        external_reference=external_reference,
    ).exists():
        raise RemittanceConflictError(
            "Partner remittance reference already exists."
        )

    groups = {
        "4100": "revenue",
    }

    if direction == "outgoing":
        groups["1500"] = "asset"
    else:
        groups["2300"] = "liability"

    currency, session, cash_mapping, ledger = _financial_context(
        mapping,
        session_id,
        groups,
    )

    calculation = calculate_commission(
        currency=currency,
        direction=direction,
        amount=amount,
        commission_method=commission_method,
        commission_mode=commission_mode,
        manual_commission=manual_commission,
        sender_discount=sender_discount,
    )

    number = next_remittance_number(
        partner_id=partner.pk,
        direction=direction,
    )

    business_date = (
        session.business_date
        if session is not None
        else timezone.localdate()
    )

    remittance = Remittance.objects.create(
        reference=reference,
        partner=partner,
        partner_account=mapping,
        currency=currency,
        direction=direction,
        number=number,
        external_reference=external_reference,
        sender_name=sender_name,
        sender_phone=sender_phone,
        receiver_name=receiver_name,
        receiver_phone=receiver_phone,
        commission_reason=commission_reason,
        commission_authorized_by=(
            user if authorization_required else None
        ),
        status="pending",
        business_date=business_date,
        created_by=user,
        notes=notes,
        **calculation,
    )

    description = (
        f"Remittance {direction} registration [{reference}]"
    )

    partner_amount = (
        remittance.payout_amount
        + remittance.receiver_commission
    )

    movement = None
    allocation = None

    if direction == "outgoing":

        movement = cash_in(
            user=user,
            reference=cash_reference,
            session_id=session.pk,
            register_account_id=cash_mapping.pk,
            counterpart_account_id=ledger["1500"].pk,
            amount=remittance.customer_amount,
            description=description,
        )

        journal = movement.journal_entry

        allocation = _post(
            user=user,
            reference=reference,
            suffix="allocation",
            business_date=business_date,
            description=description,
            lines=[
                {
                    "account_id": ledger["1500"].pk,
                    "debit": remittance.customer_amount,
                },
                {
                    "account_id": mapping.payable_account_id,
                    "credit": partner_amount,
                },
                {
                    "account_id": ledger["4100"].pk,
                    "credit": remittance.sender_commission,
                },
            ],
        )

        payment_amount = remittance.customer_amount

    else:

        journal = _post(
            user=user,
            reference=reference,
            suffix="primary",
            business_date=business_date,
            description=description,
            lines=[
                {
                    "account_id": mapping.receivable_account_id,
                    "debit": partner_amount,
                },
                {
                    "account_id": ledger["2300"].pk,
                    "credit": remittance.payout_amount,
                },
                {
                    "account_id": ledger["4100"].pk,
                    "credit": remittance.receiver_commission,
                },
            ],
        )

        payment_amount = partner_amount

    RemittancePayment.objects.create(
        reference=reference,
        remittance=remittance,
        operation="registration",
        amount=payment_amount,
        session=session,
        cash_transaction=movement,
        journal_entry=journal,
        allocation_journal=allocation,
        business_date=business_date,
        created_by=user,
        notes=notes,
    )

    _event(
        remittance=remittance,
        user=user,
        event_type="created",
        previous_status="",
        new_status="pending",
        description=notes,
    )

    return remittance


@transaction.atomic
def payout_remittance(
    *,
    user,
    reference,
    remittance_id,
    session_id,
    notes="",
):

    user = _lock_user(user)
    reference, cash_reference = _lock_reference(reference)

    session_id = _positive_id(session_id)
    notes = _text(notes)

    remittance = _lock_remittance(remittance_id)

    if remittance.direction != "incoming":
        raise RemittanceValidationError(
            "Only incoming remittances can be paid locally."
        )

    if _terminal_retry(
        remittance=remittance,
        reference=reference,
        user=user,
        operation="payout",
        session_id=session_id,
        notes=notes,
        final_status="paid",
    ):
        return remittance

    _require_pending(remittance)

    _assert_unused_reference(reference, cash_reference)

    currency, session, cash_mapping, ledger = _financial_context(
        remittance.partner_account,
        session_id,
        {"2300": "liability"},
    )

    movement = cash_out(
        user=user,
        reference=cash_reference,
        session_id=session.pk,
        register_account_id=cash_mapping.pk,
        counterpart_account_id=ledger["2300"].pk,
        amount=remittance.payout_amount,
        description=f"Remittance payout [{reference}]",
    )

    RemittancePayment.objects.create(
        reference=reference,
        remittance=remittance,
        operation="payout",
        amount=remittance.payout_amount,
        session=session,
        cash_transaction=movement,
        journal_entry=movement.journal_entry,
        business_date=session.business_date,
        created_by=user,
        notes=notes,
    )

    return _finish(
        remittance,
        user,
        "paid",
        "paid",
        notes,
    )


@transaction.atomic
def confirm_outgoing_remittance(
    *,
    user,
    remittance_id,
    confirmation,
):

    user = _lock_user(user)

    confirmation = _text(
        confirmation,
        required=True,
    )

    remittance = _lock_remittance(remittance_id)

    if remittance.direction != "outgoing":
        raise RemittanceValidationError(
            "Only outgoing remittances can be confirmed."
        )

    if remittance.status == "paid":

        if remittance.events.filter(
            event_type="confirmed",
            performed_by_id=user.pk,
            description=confirmation,
        ).exists():
            return remittance

        raise RemittanceConflictError(
            "Remittance has already been confirmed."
        )

    _require_pending(remittance)

    return _finish(
        remittance,
        user,
        "paid",
        "confirmed",
        confirmation,
    )


@transaction.atomic
def cancel_remittance(
    *,
    user,
    reference,
    remittance_id,
    reason,
    session_id=None,
    partner_unpaid_confirmed=False,
):

    user = _lock_user(user)

    reference, cash_reference = _lock_reference(reference)

    reason = _text(reason, required=True)

    remittance = _lock_remittance(remittance_id)

    direction = remittance.direction

    if direction == "outgoing":

        session_id = _positive_id(session_id)

        if partner_unpaid_confirmed is not True:
            raise RemittanceValidationError(
                "Partner must confirm that the recipient "
                "has not been paid."
            )

        operation = "refund"
        event_type = "refunded"

    else:

        if session_id is not None:
            raise RemittanceValidationError(
                "Incoming cancellation does not require a cash session."
            )

        operation = "cancellation"
        event_type = "cancelled"

    if _terminal_retry(
        remittance=remittance,
        reference=reference,
        user=user,
        operation=operation,
        session_id=session_id,
        notes=reason,
        final_status="cancelled",
    ):
        return remittance

    _require_pending(remittance)

    _assert_unused_reference(reference, cash_reference)

    groups = {"4100": "revenue"}

    if direction == "outgoing":
        groups["1500"] = "asset"
    else:
        groups["2300"] = "liability"

    mapping = remittance.partner_account

    currency, session, cash_mapping, ledger = _financial_context(
        mapping,
        session_id,
        groups,
    )

    business_date = (
        session.business_date
        if session is not None
        else timezone.localdate()
    )

    description = (
        f"Remittance {operation} [{reference}]"
    )

    partner_amount = (
        remittance.payout_amount
        + remittance.receiver_commission
    )

    movement = None
    allocation = None

    if direction == "outgoing":

        allocation = _post(
            user=user,
            reference=reference,
            suffix="allocation",
            business_date=business_date,
            description=description,
            lines=[
                {
                    "account_id": mapping.payable_account_id,
                    "debit": partner_amount,
                },
                {
                    "account_id": ledger["4100"].pk,
                    "debit": remittance.sender_commission,
                },
                {
                    "account_id": ledger["1500"].pk,
                    "credit": remittance.customer_amount,
                },
            ],
        )

        movement = cash_out(
            user=user,
            reference=cash_reference,
            session_id=session.pk,
            register_account_id=cash_mapping.pk,
            counterpart_account_id=ledger["1500"].pk,
            amount=remittance.customer_amount,
            description=description,
        )

        journal = movement.journal_entry
        payment_amount = remittance.customer_amount

    else:

        journal = _post(
            user=user,
            reference=reference,
            suffix="primary",
            business_date=business_date,
            description=description,
            lines=[
                {
                    "account_id": ledger["2300"].pk,
                    "debit": remittance.payout_amount,
                },
                {
                    "account_id": ledger["4100"].pk,
                    "debit": remittance.receiver_commission,
                },
                {
                    "account_id": mapping.receivable_account_id,
                    "credit": partner_amount,
                },
            ],
        )

        payment_amount = partner_amount

    RemittancePayment.objects.create(
        reference=reference,
        remittance=remittance,
        operation=operation,
        amount=payment_amount,
        session=session,
        cash_transaction=movement,
        journal_entry=journal,
        allocation_journal=allocation,
        business_date=business_date,
        created_by=user,
        notes=reason,
    )

    return _finish(
        remittance,
        user,
        "cancelled",
        event_type,
        reason,
    )
