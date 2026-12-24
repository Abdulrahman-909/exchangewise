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


def empty_daily_report(currency):

    return {

        "currency": currency.code,
        "currency_name": currency.name_en,
        "currency_is_active": currency.is_active,
        "decimal_places": currency.decimal_places,

        "accounts": [],
        "account_count": 0,
        "movement_account_count": 0,

        "opening_cash": ZERO,
        "cash_debit": ZERO,
        "cash_credit": ZERO,
        "net_cash_movement": ZERO,
        "closing_cash": ZERO,

        "total_revenue": ZERO,
        "total_expenses": ZERO,
        "net_profit": ZERO,

        "total_debit": ZERO,
        "total_credit": ZERO,

        "difference": ZERO,
        "is_balanced": True,
    }


def get_cash_account_ids(accounts):

    """
    Identify cash accounts through the existing
    chart of accounts hierarchy.

    Account group 1100 represents Cash.

    Descendants are included without relying on
    account name or code-prefix matching.
    """

    children = {}

    roots = []

    for account in accounts:

        children.setdefault(
            account["parent_id"],
            [],
        ).append(
            account["id"],
        )

        if (

            account["code"] == "1100"

            and account["account_type"]
            == Account.AccountType.ASSET

            and not account["is_postable"]

        ):

            roots.append(
                account["id"],
            )

    visited = set()

    pending = list(roots)

    while pending:

        account_id = pending.pop()

        if account_id in visited:

            continue

        visited.add(account_id)

        pending.extend(

            children.get(
                account_id,
                [],
            ),
        )

    return visited


def get_daily_accounts(
    *,
    currencies,
    report_date,
):

    """
    Retrieve opening balances, daily movements
    and chart metadata in one financial query.
    """

    posted_filter = Q(

        journal_lines__journal_entry__status__in=(
            LEDGER_STATUSES
        ),
    )

    opening_filter = (

        posted_filter

        & Q(
            journal_lines__journal_entry__entry_date__lt=(
                report_date
            ),
        )
    )

    daily_filter = (

        posted_filter

        & Q(
            journal_lines__journal_entry__entry_date=(
                report_date
            ),
        )
    )

    currency_ids = [

        currency.pk

        for currency in currencies
    ]

    return list(

        Account.objects.filter(

            Q(is_postable=False)

            | Q(currency_id__in=currency_ids)
        )

        .values(

            "id",
            "code",
            "name_en",
            "account_type",
            "currency_id",
            "parent_id",
            "is_postable",
            "is_active",
        )

        .annotate(

            opening_debit=Sum(

                "journal_lines__debit",
                filter=opening_filter,
            ),

            opening_credit=Sum(

                "journal_lines__credit",
                filter=opening_filter,
            ),

            daily_debit=Sum(

                "journal_lines__debit",
                filter=daily_filter,
            ),

            daily_credit=Sum(

                "journal_lines__credit",
                filter=daily_filter,
            ),
        )

        .order_by("code")
    )


def get_daily_financial_report(
    *,
    report_date=None,
    currency_code=None,
    include_empty=False,
):

    """
    Generate a read-only daily financial report.

    Opening balances contain all effective ledger
    movements before the selected business date.

    Daily movements contain posted and reversed
    journal entries on the selected date.

    Closing balances equal the opening balance
    plus the day's signed accounting movement.

    Cash totals represent ledger movements,
    including internal cash transfers.

    Different currencies are never combined.
    """

    report_date = validate_report_date(
        report_date,
    )

    if type(include_empty) is not bool:

        raise InvalidJournalEntryError(
            "include_empty must be a boolean."
        )

    currencies = get_report_currencies(
        currency_code,
    )

    reports = {

        currency.pk: empty_daily_report(
            currency,
        )

        for currency in currencies
    }

    accounts = get_daily_accounts(

        currencies=currencies,

        report_date=report_date,
    )

    cash_account_ids = get_cash_account_ids(
        accounts,
    )

    with localcontext() as context:

        context.prec = 50

        for account in accounts:

            if not account["is_postable"]:

                continue

            currency_id = account["currency_id"]

            if currency_id not in reports:

                continue

            report = reports[currency_id]

            opening_debit = (
                account["opening_debit"] or ZERO
            )

            opening_credit = (
                account["opening_credit"] or ZERO
            )

            daily_debit = (
                account["daily_debit"] or ZERO
            )

            daily_credit = (
                account["daily_credit"] or ZERO
            )

            account_type = account["account_type"]

            debit_normal = account_type in (

                Account.AccountType.ASSET,

                Account.AccountType.EXPENSE,
            )

            if debit_normal:

                opening_balance = (

                    opening_debit

                    - opening_credit
                )

                net_movement = (

                    daily_debit

                    - daily_credit
                )

            else:

                opening_balance = (

                    opening_credit

                    - opening_debit
                )

                net_movement = (

                    daily_credit

                    - daily_debit
                )

            closing_balance = (

                opening_balance

                + net_movement
            )

            has_movement = (

                daily_debit != ZERO

                or daily_credit != ZERO
            )

            if (

                not include_empty

                and opening_balance == ZERO

                and not has_movement

            ):

                continue

            is_cash = (

                account_type == Account.AccountType.ASSET

                and account["id"] in cash_account_ids
            )

            report["accounts"].append({

                "account_id": account["id"],

                "account_code": account["code"],

                "account_name": account["name_en"],

                "account_type": account_type,

                "normal_balance": (
                    "debit"
                    if debit_normal
                    else "credit"
                ),

                "is_active": account["is_active"],

                "is_cash": is_cash,

                "opening_balance": opening_balance,

                "total_debit": daily_debit,

                "total_credit": daily_credit,

                "net_movement": net_movement,

                "closing_balance": closing_balance,
            })

            report["total_debit"] += daily_debit

            report["total_credit"] += daily_credit

            if has_movement:

                report["movement_account_count"] += 1

            if is_cash:

                report["opening_cash"] += opening_balance

                report["cash_debit"] += daily_debit

                report["cash_credit"] += daily_credit

                report["closing_cash"] += closing_balance

            if account_type == Account.AccountType.REVENUE:

                report["total_revenue"] += net_movement

            elif account_type == Account.AccountType.EXPENSE:

                report["total_expenses"] += net_movement

        for report in reports.values():

            report["account_count"] = len(
                report["accounts"],
            )

            report["net_cash_movement"] = (

                report["cash_debit"]

                - report["cash_credit"]
            )

            report["net_profit"] = (

                report["total_revenue"]

                - report["total_expenses"]
            )

            report["difference"] = (

                report["total_debit"]

                - report["total_credit"]
            )

            report["is_balanced"] = (

                report["difference"] == ZERO

                and report["opening_cash"]

                + report["net_cash_movement"]

                == report["closing_cash"]
            )

    currency_reports = list(
        reports.values(),
    )

    return {

        "report_type": "daily_financial_report",

        "report_date": report_date,

        "currency_code": currency_code,

        "include_empty": include_empty,

        "currency_count": len(
            currency_reports,
        ),

        "is_balanced": all(

            report["is_balanced"]

            for report in currency_reports
        ),

        "currencies": currency_reports,
    }
