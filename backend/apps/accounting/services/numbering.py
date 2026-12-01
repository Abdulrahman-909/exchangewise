from datetime import date, datetime

from django.db import transaction
from django.utils import timezone

from apps.accounting.models import (
    JournalEntry,
    JournalSequence,
)

from .exceptions import InvalidJournalEntryError


MAX_SEQUENCE_NUMBER = 999999999999999999


@transaction.atomic
def generate_journal_number(entry_date=None):

    if entry_date is None:
        entry_date = timezone.localdate()

    if (
        not isinstance(entry_date, date)
        or isinstance(entry_date, datetime)
    ):
        raise InvalidJournalEntryError(
            "A valid entry date is required."
        )

    year = entry_date.year

    sequence, _ = (
        JournalSequence.objects
        .select_for_update()
        .get_or_create(
            year=year,
            defaults={"last_number": 0},
        )
    )

    next_number = sequence.last_number

    while True:

        next_number += 1

        if next_number > MAX_SEQUENCE_NUMBER:
            raise InvalidJournalEntryError(
                "Journal sequence limit exceeded."
            )

        entry_number = (
            f"JE-{year:04d}-{next_number:06d}"
        )

        if not JournalEntry.objects.filter(
            entry_number=entry_number
        ).exists():
            break

    sequence.last_number = next_number

    sequence.save(
        update_fields=[
            "last_number",
            "updated_at",
        ]
    )

    return entry_number
