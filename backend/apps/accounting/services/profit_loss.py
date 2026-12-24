from decimal import localcontext

from django.db.models import Q, Sum

from apps.accounting.models import Account

from .balances import LEDGER_STATUSES

from .exceptions import InvalidJournalEntryError

from .reports import (
    ZERO,
    validate_report_date,
    get_report_currencies,
)


def validate_report_period(
    *,
    date_from,
    date_to=None,
):

    if date_from is None:

        raise InvalidJournalEntryError(
            "A report start date is required."
        )

    date_from = validate_report_date(
        date_from,
    )

    date_to = validate_report_date(
        date_to,
    )

    if date_from > date_to:

        raise InvalidJournalEntryError(
            "The start date cannot be after the end date."
        )

    return date_from, date_to


def get_period_accounts(
    *,
    currencies,
    date_from,
    date_to,
    account_types=None,
):

    """
    Retrieve account movements for an inclusive
    historical reporting period.

    All financial aggregates are retrieved in one
    account query.

    Inactive accounts remain included.
    """

    period_filter = Q(

        journal_lines__journal_entry__status__in=(
            LEDGER_STATUSES
        ),

        journal_lines__journal_entry__entry_date__gte=(
            date_from
        ),

        journal_lines__journal_entry__entry_date__lte=(
            date_to
        ),
    )

    accounts = Account.objects.filter(

        is_postable=True,

        currency_id__in=[
            currency.pk
            for currency in currencies
        ],
    )

    if account_types is not None:

        accounts = accounts.filter(
            account_type__in=account_types,
        )

    return (

        accounts

        .select_related("currency")

        .annotate(

            period_debit=Sum(

                "journal_lines__debit",

                filter=period_filter,
            ),

            period_credit=Sum(

                "journal_lines__credit",

                filter=period_filter,
            ),
        )

        .order_by("code")
    )


def empty_profit_loss(currency):

    return {

        "currency": currency.code,

        "currency_name": currency.name_en,

        "currency_is_active": currency.is_active,

        "decimal_places": currency.decimal_places,

        "revenue_accounts": [],

        "expense_accounts": [],

        "revenue_account_count": 0,

        "expense_account_count": 0,

        "total_revenue": ZERO,

        "total_expenses": ZERO,

        "net_profit": ZERO,

        "result": "break_even",
    }


def get_profit_and_loss(
    *,
    date_from,
    date_to=None,
    currency_code=None,
    include_empty=False,
):

    """
    Generate a read-only, currency-specific
    Profit and Loss report.

    Revenue = credits minus debits.

    Expenses = debits minus credits.

    Reversals are recognized according to their
    own effective journal dates.

    Different currencies are never combined.
    """

    date_from, date_to = validate_report_period(

        date_from=date_from,

        date_to=date_to,
    )

    if type(include_empty) is not bool:

        raise InvalidJournalEntryError(
            "include_empty must be a boolean."
        )

    currencies = get_report_currencies(
        currency_code,
    )

    reports = {

        currency.pk: empty_profit_loss(
            currency,
        )

        for currency in currencies
    }

    accounts = get_period_accounts(

        currencies=currencies,

        date_from=date_from,

        date_to=date_to,

        account_types=(

            Account.AccountType.REVENUE,

            Account.AccountType.EXPENSE,
        ),
    )

    with localcontext() as context:

        context.prec = 50

        for account in accounts:

            debit = account.period_debit or ZERO

            credit = account.period_credit or ZERO

            if (

                not include_empty

                and debit == ZERO

                and credit == ZERO

            ):

                continue

            report = reports[account.currency_id]

            is_revenue = (

                account.account_type

                == Account.AccountType.REVENUE
            )

            if is_revenue:

                amount = credit - debit

            else:

                amount = debit - credit

            row = {

                "account_id": account.pk,

                "account_code": account.code,

                "account_name": account.name_en,

                "account_type": account.account_type,

                "is_active": account.is_active,

                "total_debit": debit,

                "total_credit": credit,

                "amount": amount,
            }

            if is_revenue:

                report["revenue_accounts"].append(
                    row,
                )

                report["total_revenue"] += amount

            else:

                report["expense_accounts"].append(
                    row,
                )

                report["total_expenses"] += amount

        for report in reports.values():

            report["revenue_account_count"] = len(

                report["revenue_accounts"],
            )

            report["expense_account_count"] = len(

                report["expense_accounts"],
            )

            report["net_profit"] = (

                report["total_revenue"]

                - report["total_expenses"]
            )

            if report["net_profit"] > ZERO:

                report["result"] = "profit"

            elif report["net_profit"] < ZERO:

                report["result"] = "loss"

    currency_reports = list(
        reports.values(),
    )

    return {

        "report_type": "profit_and_loss",

        "date_from": date_from,

        "date_to": date_to,

        "currency_code": currency_code,

        "include_empty": include_empty,

        "currency_count": len(
            currency_reports,
        ),

        "currencies": currency_reports,
    }
