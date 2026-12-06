from hashlib import sha256

from django.db import connection

from apps.treasury.models import CashTransaction

from .exceptions import (
    DuplicateCashTransactionError,
    TreasuryAccountingError,
)

from .validators import validate_cash_amount


def lock_transaction_reference(reference):

    if not connection.in_atomic_block:

        raise TreasuryAccountingError(
            "Reference locking requires an atomic transaction."
        )

    digest = sha256(
        f"treasury:{reference}".encode("utf-8")
    ).digest()

    lock_key = int.from_bytes(
        digest[:8],
        byteorder="big",
        signed=True,
    )

    with connection.cursor() as cursor:

        cursor.execute(
            "SELECT pg_advisory_xact_lock(%s)",
            [lock_key],
        )


def find_existing_transaction(reference):

    return (
        CashTransaction.objects
        .select_related(
            "currency",
            "journal_entry",
        )
        .filter(reference=reference)
        .first()
    )


def resolve_existing_cash_in(
    *,
    movement,
    user,
    session_id,
    register_account_id,
    counterpart_account_id,
    amount,
    description,
):

    def reject():

        raise DuplicateCashTransactionError(
            "Transaction reference already exists "
            "with different request details."
        )

    if (
        movement.transaction_type != "cash_in"
        or movement.created_by_id != user.pk
        or movement.destination_session_id != session_id
        or movement.destination_account_id != register_account_id
        or movement.description != description
    ):

        reject()

    amount = validate_cash_amount(
        amount,
        movement.currency,
    )

    if movement.amount != amount:

        reject()

    journal = movement.journal_entry

    if (
        journal.status != "posted"
        or journal.source_type != "treasury"
        or journal.source_reference != str(movement.reference)
    ):

        raise TreasuryAccountingError(
            "Existing treasury journal is inconsistent."
        )

    counterpart_exists = journal.lines.filter(
        account_id=counterpart_account_id,
        debit=0,
        credit=movement.amount,
    ).exists()

    if not counterpart_exists:

        reject()

    return movement



def resolve_existing_cash_out(
    *,
    movement,
    user,
    session_id,
    register_account_id,
    counterpart_account_id,
    amount,
    description,
):

    def reject():

        raise DuplicateCashTransactionError(
            "Transaction reference already exists "
            "with different request details."
        )

    if (
        movement.transaction_type != "cash_out"
        or movement.created_by_id != user.pk
        or movement.source_session_id != session_id
        or movement.source_account_id != register_account_id
        or movement.description != description
    ):

        reject()

    amount = validate_cash_amount(
        amount,
        movement.currency,
    )

    if movement.amount != amount:

        reject()

    journal = movement.journal_entry

    if (
        journal.status != "posted"
        or journal.source_type != "treasury"
        or journal.source_reference != str(movement.reference)
    ):

        raise TreasuryAccountingError(
            "Existing treasury journal is inconsistent."
        )

    counterpart_exists = journal.lines.filter(
        account_id=counterpart_account_id,
        debit=movement.amount,
        credit=0,
    ).exists()

    if not counterpart_exists:

        reject()

    return movement



def resolve_existing_cash_transfer(
    *,
    movement,
    user,
    source_session_id,
    destination_session_id,
    source_register_account_id,
    destination_register_account_id,
    amount,
    description,
):

    def reject():

        raise DuplicateCashTransactionError(
            "Transaction reference already exists "
            "with different request details."
        )

    if (
        movement.transaction_type != "transfer"
        or movement.created_by_id != user.pk
        or movement.source_session_id != source_session_id
        or movement.destination_session_id != destination_session_id
        or movement.source_account_id != source_register_account_id
        or movement.destination_account_id != destination_register_account_id
        or movement.description != description
    ):

        reject()

    amount = validate_cash_amount(
        amount,
        movement.currency,
    )

    if movement.amount != amount:

        reject()

    journal = movement.journal_entry

    if (
        journal.status != "posted"
        or journal.source_type != "treasury"
        or journal.source_reference != str(movement.reference)
        or journal.created_by_id != movement.created_by_id
        or journal.entry_date != movement.transaction_date
    ):

        raise TreasuryAccountingError(
            "Existing treasury journal is inconsistent."
        )

    lines = list(journal.lines.all())

    if len(lines) != 2:

        raise TreasuryAccountingError(
            "Existing transfer journal has invalid lines."
        )

    source_valid = any(
        line.account_id == movement.source_account.account_id
        and line.debit == 0
        and line.credit == movement.amount
        for line in lines
    )

    destination_valid = any(
        line.account_id == movement.destination_account.account_id
        and line.debit == movement.amount
        and line.credit == 0
        for line in lines
    )

    if not source_valid or not destination_valid:

        raise TreasuryAccountingError(
            "Existing transfer journal lines are inconsistent."
        )

    return movement
