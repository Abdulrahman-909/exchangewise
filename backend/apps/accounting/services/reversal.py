from datetime import date, datetime
from decimal import Decimal, localcontext
from collections import defaultdict

from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone

from apps.accounting.models import (
    Account,
    JournalEntry,
    JournalEntryLine,
)
from apps.currencies.models import Currency

from .exceptions import (
    AccountingPermissionError,
    AlreadyReversedError,
    InvalidReversalError,
)

from .numbering import generate_journal_number
from .validators import validate_posting_user


User = get_user_model()


@transaction.atomic
def reverse_journal_entry(
    *,
    user,
    entry_id,
    reason,
    reversal_date=None,
):

    validate_posting_user(user)

    try:

        user = (
            User.objects
            .select_for_update()
            .get(pk=user.pk)
        )

    except User.DoesNotExist:

        raise AccountingPermissionError(
            "Reversal user does not exist."
        )

    validate_posting_user(user)

    if (
        not isinstance(entry_id, int)
        or isinstance(entry_id, bool)
        or entry_id <= 0
    ):

        raise InvalidReversalError(
            "A valid journal entry ID is required."
        )

    if not isinstance(reason, str):

        raise InvalidReversalError(
            "Reversal reason must be a string."
        )

    reason = reason.strip()

    if not reason:

        raise InvalidReversalError(
            "Reversal reason is required."
        )

    if len(reason) > 1000:

        raise InvalidReversalError(
            "Reversal reason is too long."
        )

    if reversal_date is None:

        reversal_date = timezone.localdate()

    if (
        not isinstance(reversal_date, date)
        or isinstance(reversal_date, datetime)
    ):

        raise InvalidReversalError(
            "A valid reversal date is required."
        )

    if reversal_date > timezone.localdate():

        raise InvalidReversalError(
            "Future reversal dates are not allowed."
        )

    try:

        original = (
            JournalEntry.objects
            .select_for_update()
            .get(pk=entry_id)
        )

    except JournalEntry.DoesNotExist:

        raise InvalidReversalError(
            "Journal entry does not exist."
        )

    if original.status == JournalEntry.Status.REVERSED:

        raise AlreadyReversedError(
            "Journal entry has already been reversed."
        )

    if original.status != JournalEntry.Status.POSTED:

        raise InvalidReversalError(
            "Only posted entries can be reversed."
        )

    if (
        original.source_type
        == JournalEntry.SourceType.REVERSAL
    ):

        raise InvalidReversalError(
            "Reversal entries cannot be reversed directly."
        )

    if original.source_type not in (
        JournalEntry.SourceType.MANUAL,
        JournalEntry.SourceType.OPENING,
    ):

        raise InvalidReversalError(
            "Module-generated journals must be reversed "
            "through their originating financial workflow."
        )

    if reversal_date < original.entry_date:

        raise InvalidReversalError(
            "Reversal date cannot precede original entry."
        )

    if JournalEntry.objects.filter(
        reversal_of=original
    ).exists():

        raise AlreadyReversedError(
            "A reversal entry already exists."
        )

    # Posted journal lines are immutable at database level.
    # The original journal entry remains locked.
    original_lines = list(
        original.lines
        .order_by("line_number")
    )

    if len(original_lines) < 2:

        raise InvalidReversalError(
            "Original entry has insufficient lines."
        )

    account_ids = {
        line.account_id
        for line in original_lines
    }

    accounts = {
        account.pk: account
        for account in (
            Account.objects
            .select_for_update()
            .filter(pk__in=account_ids)
            .order_by("pk")
        )
    }

    if len(accounts) != len(account_ids):

        raise InvalidReversalError(
            "Original account is missing."
        )

    currency_ids = {
        account.currency_id
        for account in accounts.values()
        if account.currency_id is not None
    }

    currencies = {
        currency.pk: currency
        for currency in (
            Currency.objects
            .select_for_update()
            .filter(pk__in=currency_ids)
            .order_by("pk")
        )
    }

    totals = defaultdict(
        lambda: [Decimal("0"), Decimal("0")]
    )

    with localcontext() as context:

        context.prec = 50

        for line in original_lines:

            account = accounts[line.account_id]

            if (
                account.currency_id is None
                or account.currency_id not in currencies
            ):

                raise InvalidReversalError(
                    "Original account currency is missing."
                )

            if (
                not line.debit.is_finite()
                or not line.credit.is_finite()
                or line.debit < 0
                or line.credit < 0
                or (
                    (line.debit > 0)
                    == (line.credit > 0)
                )
            ):

                raise InvalidReversalError(
                    "Original journal line is invalid."
                )

            totals[account.currency_id][0] += line.debit
            totals[account.currency_id][1] += line.credit

        for debit, credit in totals.values():

            if debit != credit:

                raise InvalidReversalError(
                    "Original journal entry is unbalanced."
                )

    entry_number = generate_journal_number(
        reversal_date
    )

    reversal = JournalEntry.objects.create(
        entry_number=entry_number,
        entry_date=reversal_date,
        description=(
            f"Reversal of {original.entry_number}: "
            f"{reason}"
        ),
        source_type=JournalEntry.SourceType.REVERSAL,
        source_reference=f"REV-{original.pk}",
        status=JournalEntry.Status.DRAFT,
        reversal_of=original,
        created_by=user,
    )

    reversal_lines = []

    for line in original_lines:

        reversal_lines.append(
            JournalEntryLine(
                journal_entry=reversal,
                account_id=line.account_id,
                line_number=line.line_number,
                debit=line.credit,
                credit=line.debit,
                description=(
                    f"Reversal: {line.description}"
                )[:255],
            )
        )

    JournalEntryLine.objects.bulk_create(
        reversal_lines
    )

    reversal.status = JournalEntry.Status.POSTED

    reversal.posted_by = user

    reversal.posted_at = timezone.now()

    reversal.save(
        update_fields=[
            "status",
            "posted_by",
            "posted_at",
            "updated_at",
        ]
    )

    original.status = JournalEntry.Status.REVERSED

    original.save(
        update_fields=[
            "status",
            "updated_at",
        ]
    )

    return reversal
