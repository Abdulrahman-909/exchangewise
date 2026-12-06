from datetime import date, datetime
from decimal import Decimal
from types import SimpleNamespace

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.accounting.models import (
    Account,
    JournalEntry,
    JournalEntryLine,
)
from apps.currencies.models import Currency

from .exceptions import (
    AccountingPermissionError,
    InvalidAccountError,
    InvalidJournalEntryError,
)

from .idempotency import (
    find_existing_entry,
    resolve_existing_entry,
)

from .numbering import generate_journal_number

from .validators import (
    validate_entry_balance,
    validate_line,
    validate_posting_user,
)


User = get_user_model()

ZERO = Decimal("0")

MAX_JOURNAL_LINES = 1000


def post_journal_entry(
    *,
    user,
    description,
    lines,
    entry_date=None,
    source_type=JournalEntry.SourceType.MANUAL,
    source_reference="",
):

    return _post_journal_entry(
        user=user,
        description=description,
        lines=lines,
        entry_date=entry_date,
        source_type=source_type,
        source_reference=source_reference,
        permission_validator=validate_posting_user,
    )


@transaction.atomic
def _post_journal_entry(
    *,
    user,
    description,
    lines,
    entry_date=None,
    source_type=JournalEntry.SourceType.MANUAL,
    source_reference="",
    permission_validator=validate_posting_user,
):

    permission_validator(user)

    try:

        user = (
            User.objects
            .select_for_update()
            .get(pk=user.pk)
        )

    except User.DoesNotExist:

        raise AccountingPermissionError(
            "Posting user does not exist."
        )

    permission_validator(user)

    requested_entry_date = entry_date

    if entry_date is None:

        entry_date = timezone.localdate()

    if (
        not isinstance(entry_date, date)
        or isinstance(entry_date, datetime)
    ):

        raise InvalidJournalEntryError(
            "A valid entry date is required."
        )

    if entry_date > timezone.localdate():

        raise InvalidJournalEntryError(
            "Future journal dates are not allowed."
        )

    if not isinstance(description, str):

        raise InvalidJournalEntryError(
            "Description must be a string."
        )

    description = description.strip()

    if not description:

        raise InvalidJournalEntryError(
            "Journal description is required."
        )

    if len(description) > 1000:

        raise InvalidJournalEntryError(
            "Journal description is too long."
        )

    if source_type not in JournalEntry.SourceType.values:

        raise InvalidJournalEntryError(
            "Invalid journal source type."
        )

    if source_type == JournalEntry.SourceType.REVERSAL:

        raise InvalidJournalEntryError(
            "Use the dedicated reversal service."
        )

    if not isinstance(source_reference, str):

        raise InvalidJournalEntryError(
            "Source reference must be a string."
        )

    source_reference = source_reference.strip()

    if len(source_reference) > 100:

        raise InvalidJournalEntryError(
            "Source reference is too long."
        )

    if not isinstance(lines, (list, tuple)):

        raise InvalidJournalEntryError(
            "Journal lines must be a list or tuple."
        )

    if not 2 <= len(lines) <= MAX_JOURNAL_LINES:

        raise InvalidJournalEntryError(
            "Journal entry requires 2 to 1000 lines."
        )

    account_ids = set()

    for line in lines:

        if not isinstance(line, dict):

            raise InvalidJournalEntryError(
                "Each journal line must be a dictionary."
            )

        account_id = line.get("account_id")

        if (
            not isinstance(account_id, int)
            or isinstance(account_id, bool)
            or account_id <= 0
        ):

            raise InvalidAccountError(
                "A valid account ID is required."
            )

        account_ids.add(account_id)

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

        raise InvalidAccountError(
            "One or more accounts do not exist."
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

    existing_entry = find_existing_entry(
        source_type=source_type,
        source_reference=source_reference,
    )

    require_active = existing_entry is None

    validated_lines = []

    for line in lines:

        account = accounts[line["account_id"]]

        if account.currency_id is not None:

            account.currency = currencies[
                account.currency_id
            ]

        debit, credit = validate_line(
            account=account,
            debit=line.get("debit", ZERO),
            credit=line.get("credit", ZERO),
            require_active=require_active,
        )

        line_description = line.get(
            "description",
            "",
        )

        if not isinstance(line_description, str):

            raise InvalidJournalEntryError(
                "Line description must be a string."
            )

        if len(line_description) > 255:

            raise InvalidJournalEntryError(
                "Line description is too long."
            )

        validated_lines.append(
            SimpleNamespace(
                account=account,
                debit=debit,
                credit=credit,
                description=line_description,
            )
        )

    validate_entry_balance(
        validated_lines,
        require_active=require_active,
    )

    def resolve_duplicate(existing_entry):

        return resolve_existing_entry(
            entry=existing_entry,
            user=user,
            entry_date=requested_entry_date,
            description=description,
            lines=validated_lines,
        )

    if existing_entry is not None:

        return resolve_duplicate(existing_entry)

    try:

        with transaction.atomic():

            entry_number = generate_journal_number(
                entry_date
            )

            entry = JournalEntry.objects.create(
                entry_number=entry_number,
                entry_date=entry_date,
                description=description,
                source_type=source_type,
                source_reference=source_reference,
                status=JournalEntry.Status.DRAFT,
                created_by=user,
            )

    except IntegrityError as exc:

        constraint_name = getattr(
            getattr(exc.__cause__, "diag", None),
            "constraint_name",
            None,
        )

        if (
            constraint_name
            != "journal_unique_source_reference"
        ):

            raise

        existing_entry = find_existing_entry(
            source_type=source_type,
            source_reference=source_reference,
        )

        if existing_entry is None:

            raise

        return resolve_duplicate(existing_entry)

    journal_lines = []

    for index, line in enumerate(
        validated_lines,
        start=1,
    ):

        journal_lines.append(
            JournalEntryLine(
                journal_entry=entry,
                account=line.account,
                line_number=index,
                debit=line.debit,
                credit=line.credit,
                description=line.description,
            )
        )

    JournalEntryLine.objects.bulk_create(
        journal_lines
    )

    entry.status = JournalEntry.Status.POSTED

    entry.posted_by = user

    entry.posted_at = timezone.now()

    entry.save(
        update_fields=[
            "status",
            "posted_by",
            "posted_at",
            "updated_at",
        ]
    )

    return entry
