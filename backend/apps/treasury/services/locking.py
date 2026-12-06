from django.db import connection

from apps.accounting.models import Account

from apps.treasury.models import (
    CashSession,
    CashRegisterAccount,
)

from .exceptions import (
    TreasuryAccountingError,
    CashSessionNotFoundError,
    RegisterAccountNotFoundError,
)

from .validators import validate_positive_id


def lock_records(
    *,
    model,
    record_ids,
    not_found_error,
    error_message,
):

    if not connection.in_atomic_block:

        raise TreasuryAccountingError(
            "Record locking requires an atomic transaction."
        )

    ids = sorted({
        validate_positive_id(record_id)
        for record_id in record_ids
    })

    records = {
        record.pk: record
        for record in (
            model.objects
            .select_for_update()
            .filter(pk__in=ids)
            .order_by("pk")
        )
    }

    if len(records) != len(ids):

        raise not_found_error(
            error_message
        )

    return records


def lock_cash_sessions(*, session_ids):

    return lock_records(
        model=CashSession,
        record_ids=session_ids,
        not_found_error=CashSessionNotFoundError,
        error_message="One or more cash sessions do not exist.",
    )


def lock_register_accounts(*, register_account_ids):

    return lock_records(
        model=CashRegisterAccount,
        record_ids=register_account_ids,
        not_found_error=RegisterAccountNotFoundError,
        error_message="One or more register accounts do not exist.",
    )


def lock_ledger_accounts(*, account_ids):

    return lock_records(
        model=Account,
        record_ids=account_ids,
        not_found_error=TreasuryAccountingError,
        error_message="One or more ledger accounts do not exist.",
    )
