from datetime import timedelta

from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from apps.treasury.models import (
    CashCount,
    CashSession,
    CashTransaction,
    CashRegisterAccount,
    HistoricalSessionRecovery,
)

from .balances import (
    get_register_account_balance,
    get_session_balance,
)

from .counts import (
    create_cash_count,
    validate_count_notes,
)

from .exceptions import (
    TreasuryPermissionError,
    TreasuryValidationError,
    CashSessionNotFoundError,
    InvalidCashSessionError,
    TreasuryAccountingError,
)

from .locking import (
    lock_register_accounts,
    lock_ledger_accounts,
)

from .sessions import (
    lock_operation_user,
    _finalize_cash_session,
)

from .validators import (
    validate_positive_id,
    validate_text,
    validate_active_register_account,
)


@transaction.atomic
def recover_historical_session(
    *,
    user,
    session_id,
    reason,
    counts=None,
    discrepancy_reason="",
):

    user = lock_operation_user(user)

    if user.role not in ("owner", "manager"):
        raise TreasuryPermissionError(
            "Historical recovery requires management permission."
        )

    session_id = validate_positive_id(
        session_id,
        field_name="Session ID",
    )

    reason = validate_text(
        reason,
        field_name="Recovery reason",
        max_length=1000,
        required=True,
    )

    if "\x00" in reason:
        raise TreasuryValidationError(
            "Invalid recovery reason."
        )

    try:
        session = CashSession.objects.select_for_update().get(
            pk=session_id,
        )

    except CashSession.DoesNotExist as exc:
        raise CashSessionNotFoundError(
            "Cash session does not exist."
        ) from exc

    if (
        session.status != CashSession.Status.OPEN
        or session.business_date >= timezone.localdate()
    ):
        raise InvalidCashSessionError(
            "Recovery requires a historical open cash session."
        )

    if counts is None:
        counts = {}

    if not isinstance(counts, dict):
        raise TreasuryValidationError(
            "Recovery counts must be provided explicitly."
        )

    mapping_ids = list(
        CashRegisterAccount.objects.filter(
            register_id=session.register_id,
        ).order_by("pk").values_list("pk", flat=True)
    )

    mappings = lock_register_accounts(
        register_account_ids=mapping_ids,
    )

    active_mappings = [
        mapping for mapping in mappings.values()
        if mapping.is_active
    ]

    if not active_mappings:
        raise InvalidCashSessionError(
            "No active register accounts."
        )

    accounts = lock_ledger_accounts(
        account_ids=[
            mapping.account_id for mapping in active_mappings
        ],
    )

    existing = set(
        CashCount.objects.filter(
            session=session,
        ).values_list("register_account_id", "count_type")
    )

    required = {
        (mapping.pk, count_type)
        for mapping in active_mappings
        for count_type in ("opening", "closing")
    }

    missing = required - existing

    if set(counts) != missing:
        raise TreasuryValidationError(
            "Provide exactly the missing cash counts. "
            "Existing counts cannot be replaced."
        )

    HistoricalSessionRecovery.objects.create(
        session=session,
        recovered_by=user,
        reason=reason,
    )

    for mapping in active_mappings:

        mapping.account = accounts[mapping.account_id]

        validate_active_register_account(mapping)

        for count_type in ("opening", "closing"):

            key = (mapping.pk, count_type)

            if key not in missing:
                continue

            entry = counts[key]

            if not isinstance(entry, dict):
                raise TreasuryValidationError(
                    "A count amount and supporting evidence are required."
                )

            if "amount" not in entry or "evidence" not in entry:
                raise TreasuryValidationError(
                    "A count amount and supporting evidence are required."
                )

            evidence = validate_text(
                entry["evidence"],
                field_name="Count evidence",
                max_length=850,
                required=True,
            )

            notes = validate_count_notes(
                f"Historical recovery: Late {count_type} "
                f"count. Evidence: {evidence}"
            )

            if count_type == "opening":

                has_movements = CashTransaction.objects.filter(
                    Q(
                        source_session_id=session.pk,
                        source_account_id=mapping.pk,
                    )
                    |
                    Q(
                        destination_session_id=session.pk,
                        destination_account_id=mapping.pk,
                    )
                ).exists()

                if has_movements:
                    raise InvalidCashSessionError(
                        "Missing historical opening counts with "
                        "existing movements require separate reconciliation."
                    )

                expected = get_register_account_balance(
                    user=user,
                    register_account_id=mapping.pk,
                    as_of=session.business_date - timedelta(days=1),
                )["balance"]

            else:

                expected = get_session_balance(
                    user=user,
                    session_id=session.pk,
                    register_account_id=mapping.pk,
                )["expected_balance"]

                ledger = get_register_account_balance(
                    user=user,
                    register_account_id=mapping.pk,
                    as_of=session.business_date,
                )["balance"]

                if expected != ledger:
                    raise TreasuryAccountingError(
                        "Historical session and ledger balances do not match."
                    )

            create_cash_count(
                user=user,
                session=session,
                mapping=mapping,
                count_type=count_type,
                expected_amount=expected,
                counted_amount=entry["amount"],
                notes=notes,
            )

    return _finalize_cash_session(
        user=user,
        session=session,
        discrepancy_reason=discrepancy_reason,
    )
