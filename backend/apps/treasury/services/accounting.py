from django.db import connection

from apps.accounting.models import JournalEntry

from apps.accounting.services.posting import (
    _post_journal_entry,
)

from apps.accounting.services.exceptions import (
    AccountingError,
)

from .exceptions import (
    TreasuryAccountingError,
    TreasuryValidationError,
)

from .validators import (
    validate_operation_user,
    validate_business_date,
    validate_text,
)


def _post_treasury_journal(
    *,
    user,
    description,
    lines,
    entry_date,
    source_reference,
):

    validate_operation_user(user)

    if not connection.in_atomic_block:

        raise TreasuryAccountingError(
            "Treasury posting requires an atomic transaction."
        )

    if entry_date is None:

        raise TreasuryValidationError(
            "Treasury entry date is required."
        )

    entry_date = validate_business_date(entry_date)

    description = validate_text(
        description,
        field_name="Description",
        max_length=1000,
    )

    source_reference = validate_text(
        source_reference,
        field_name="Source reference",
        max_length=100,
    )

    if not isinstance(lines, (list, tuple)):

        raise TreasuryValidationError(
            "Treasury journal lines must be a list or tuple."
        )

    if len(lines) != 2:

        raise TreasuryValidationError(
            "Treasury journals require exactly two lines."
        )

    try:

        return _post_journal_entry(
            user=user,
            description=description,
            lines=lines,
            entry_date=entry_date,
            source_type=JournalEntry.SourceType.TREASURY,
            source_reference=source_reference,
            permission_validator=validate_operation_user,
        )

    except AccountingError as exc:

        raise TreasuryAccountingError(
            str(exc)
        ) from exc
