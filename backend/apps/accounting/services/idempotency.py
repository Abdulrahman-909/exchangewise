from apps.accounting.models import JournalEntry

from .exceptions import DuplicateTransactionError


def find_existing_entry(
    *,
    source_type,
    source_reference,
):

    if not source_reference:
        return None

    return (
        JournalEntry.objects
        .filter(
            source_type=source_type,
            source_reference=source_reference,
        )
        .first()
    )


def resolve_existing_entry(
    *,
    entry,
    user,
    entry_date,
    description,
    lines,
):

    if entry.status != JournalEntry.Status.POSTED:

        raise DuplicateTransactionError(
            "The source reference is already in use."
        )

    if (
        entry.created_by_id != user.pk
        or (
            entry_date is not None
            and entry.entry_date != entry_date
        )
        or entry.description != description
    ):

        raise DuplicateTransactionError(
            "The source reference belongs to a different request."
        )

    existing_lines = list(
        entry.lines
        .order_by("line_number")
        .values_list(
            "account_id",
            "debit",
            "credit",
            "description",
        )
    )

    requested_lines = [
        (
            line.account.pk,
            line.debit,
            line.credit,
            line.description,
        )
        for line in lines
    ]

    if existing_lines != requested_lines:

        raise DuplicateTransactionError(
            "The source reference has different journal lines."
        )

    return entry
