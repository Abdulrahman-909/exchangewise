import re

from decimal import Decimal, localcontext

from django.utils import timezone

from apps.currencies.models import Currency

from .balances import (
    get_all_account_balances,
    validate_balance_date,
)

from .exceptions import (
    InvalidCurrencyError,
    InvalidJournalEntryError,
)


ZERO = Decimal("0")


def validate_report_date(as_of):

    if as_of is None:
        as_of = timezone.localdate()

    validate_balance_date(as_of)

    if as_of > timezone.localdate():

        raise InvalidJournalEntryError(
            "Future report dates are not allowed."
        )

    return as_of


def get_report_currencies(currency_code=None):

    queryset = Currency.objects.order_by("code")

    if currency_code is not None:

        if (
            not isinstance(currency_code, str)
            or re.fullmatch(
                r"[A-Z]{3}",
                currency_code,
            ) is None
        ):

            raise InvalidCurrencyError(
                "Currency code must contain three uppercase letters."
            )

        queryset = queryset.filter(
            code=currency_code,
        )

    currencies = list(queryset)

    if currency_code is not None and not currencies:

        raise InvalidCurrencyError(
            "The selected currency does not exist."
        )

    # Inactive currencies must remain available for
    # historical financial reporting.

    return currencies


def empty_trial_balance(currency):

    return {
        "currency": currency.code,
        "currency_name": currency.name_en,
        "currency_is_active": currency.is_active,
        "decimal_places": currency.decimal_places,

        "accounts": [],

        "account_count": 0,

        "total_posted_debit": ZERO,
        "total_posted_credit": ZERO,

        "total_debit_balance": ZERO,
        "total_credit_balance": ZERO,

        "difference": ZERO,
        "is_balanced": True,
    }


def get_trial_balance(
    *,
    as_of=None,
    currency_code=None,
    include_empty=False,
):

    """
    Generate a read-only trial balance.

    Balances are cumulative through the selected date.

    Posted and reversed journal entries are included.

    Draft entries are excluded.

    Original reversed entries remain in historical
    accounting totals. Their separate reversing entries
    offset them on the appropriate effective date.

    All financial totals remain currency-specific.
    """

    as_of = validate_report_date(as_of)

    if type(include_empty) is not bool:

        raise InvalidJournalEntryError(
            "include_empty must be a boolean."
        )

    currencies = get_report_currencies(
        currency_code,
    )

    currency_reports = {

        currency.code: empty_trial_balance(
            currency,
        )

        for currency in currencies
    }

    # Reuse the established accounting balance service.
    # Historical balances must include inactive accounts.

    accounts = get_all_account_balances(
        currency_code=currency_code,
        as_of=as_of,
        include_inactive=True,
    )

    with localcontext() as context:

        context.prec = 50

        for account in accounts:

            debit = account["total_debit"]
            credit = account["total_credit"]

            if (
                not include_empty
                and debit == ZERO
                and credit == ZERO
            ):

                continue

            net_debit = debit - credit

            debit_balance = max(
                net_debit,
                ZERO,
            )

            credit_balance = max(
                -net_debit,
                ZERO,
            )

            currency_report = currency_reports[
                account["currency"]
            ]

            currency_report["accounts"].append({

                "account_id": account["account_id"],

                "account_code": account["account_code"],

                "account_name": account["account_name"],

                "account_type": account["account_type"],

                "normal_balance": account["normal_balance"],

                "total_debit": debit,

                "total_credit": credit,

                "debit_balance": debit_balance,

                "credit_balance": credit_balance,
            })

            currency_report["total_posted_debit"] += debit

            currency_report["total_posted_credit"] += credit

            currency_report["total_debit_balance"] += (
                debit_balance
            )

            currency_report["total_credit_balance"] += (
                credit_balance
            )

        for report in currency_reports.values():

            report["account_count"] = len(
                report["accounts"],
            )

            report["difference"] = (

                report["total_debit_balance"]

                - report["total_credit_balance"]
            )

            report["is_balanced"] = (

                report["difference"] == ZERO

                and report["total_posted_debit"]
                == report["total_posted_credit"]
            )

    reports = list(
        currency_reports.values(),
    )

    return {

        "report_type": "trial_balance",

        "as_of": as_of,

        "currency_code": currency_code,

        "include_empty": include_empty,

        "currency_count": len(reports),

        "is_balanced": all(

            report["is_balanced"]

            for report in reports
        ),

        "currencies": reports,
    }
