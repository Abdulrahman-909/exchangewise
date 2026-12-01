import re

from datetime import date, datetime
from decimal import Decimal, localcontext

from django.db.models import Q, Sum

from apps.accounting.models import (
    Account,
    JournalEntry,
    JournalEntryLine,
)

from .exceptions import (
    AccountNotFoundError,
    InvalidAccountError,
    InvalidJournalEntryError,
)


ZERO = Decimal("0")


LEDGER_STATUSES = (
    JournalEntry.Status.POSTED,
    JournalEntry.Status.REVERSED,
)


def validate_balance_date(as_of):

    if as_of is None:
        return

    if (
        not isinstance(as_of, date)
        or isinstance(as_of, datetime)
    ):

        raise InvalidJournalEntryError(
            "A valid balance date is required."
        )


def get_balance_accounts_queryset(*, as_of=None):

    validate_balance_date(as_of)

    ledger_filter = Q(
        journal_lines__journal_entry__status__in=LEDGER_STATUSES
    )

    if as_of is not None:

        ledger_filter &= Q(
            journal_lines__journal_entry__entry_date__lte=as_of
        )

    return (
        Account.objects
        .select_related("currency")
        .annotate(
            ledger_total_debit=Sum(
                "journal_lines__debit",
                filter=ledger_filter,
            ),
            ledger_total_credit=Sum(
                "journal_lines__credit",
                filter=ledger_filter,
            ),
        )
    )


def validate_balance_account(account):

    if not account.is_postable:

        raise InvalidAccountError(
            "Balance requires a postable account."
        )

    if account.currency_id is None:

        raise InvalidAccountError(
            "Account has no currency."
        )

    return account


def get_balance_account(account_id, *, as_of=None):

    if (
        not isinstance(account_id, int)
        or isinstance(account_id, bool)
        or account_id <= 0
    ):

        raise InvalidAccountError(
            "A valid account ID is required."
        )

    try:

        account = (
            get_balance_accounts_queryset(as_of=as_of)
            .get(pk=account_id)
        )

    except Account.DoesNotExist:

        raise AccountNotFoundError(
            "Account does not exist."
        )

    return validate_balance_account(account)


def get_ledger_lines(*, as_of=None):

    validate_balance_date(as_of)

    queryset = JournalEntryLine.objects.filter(
        journal_entry__status__in=LEDGER_STATUSES
    )

    if as_of is not None:

        queryset = queryset.filter(
            journal_entry__entry_date__lte=as_of
        )

    return queryset


def calculate_normal_balance(
    *,
    account,
    debit,
    credit,
):

    with localcontext() as context:

        context.prec = 50

        if account.normal_balance == "debit":

            return debit - credit

        return credit - debit


def build_account_balance_result(*, account, as_of=None):

    debit = account.ledger_total_debit or ZERO
    credit = account.ledger_total_credit or ZERO

    balance = calculate_normal_balance(
        account=account,
        debit=debit,
        credit=credit,
    )

    return {
        "account_id": account.pk,
        "account_code": account.code,
        "account_name": account.name_en,
        "account_type": account.account_type,
        "currency": account.currency.code,
        "normal_balance": account.normal_balance,
        "total_debit": debit,
        "total_credit": credit,
        "balance": balance,
        "as_of": as_of,
    }


def get_account_totals(
    *,
    account_id,
    as_of=None,
):

    account = get_balance_account(
        account_id,
        as_of=as_of,
    )

    return build_account_balance_result(
        account=account,
        as_of=as_of,
    )


def get_account_balance(
    *,
    account_id,
    as_of=None,
):

    totals = get_account_totals(
        account_id=account_id,
        as_of=as_of,
    )

    return totals["balance"]


def get_account_balance_by_code(
    *,
    account_code,
    as_of=None,
):

    if not isinstance(account_code, str):

        raise InvalidAccountError(
            "Account code must be a string."
        )

    account_code = account_code.strip()

    if not account_code:

        raise InvalidAccountError(
            "Account code is required."
        )

    try:

        account = (
            get_balance_accounts_queryset(as_of=as_of)
            .get(code=account_code)
        )

    except Account.DoesNotExist:

        raise InvalidAccountError(
            "Account code does not exist."
        )

    validate_balance_account(account)

    result = build_account_balance_result(
        account=account,
        as_of=as_of,
    )

    return result["balance"]


def get_all_account_balances(
    *,
    currency_code=None,
    as_of=None,
    include_inactive=False,
):

    validate_balance_date(as_of)

    if currency_code is not None:

        if (
            not isinstance(currency_code, str)
            or re.fullmatch(r"[A-Z]{3}", currency_code) is None
        ):

            raise InvalidJournalEntryError(
                "Currency code must contain three uppercase letters."
            )

    if type(include_inactive) is not bool:

        raise InvalidJournalEntryError(
            "include_inactive must be a boolean."
        )

    accounts = (
        get_balance_accounts_queryset(as_of=as_of)
        .filter(
            is_postable=True,
            currency__isnull=False,
        )
        .order_by("code")
    )

    if not include_inactive:

        accounts = accounts.filter(
            is_active=True
        )

    if currency_code is not None:

        accounts = accounts.filter(
            currency__code=currency_code
        )

    return [
        build_account_balance_result(
            account=account,
            as_of=as_of,
        )
        for account in accounts
    ]
