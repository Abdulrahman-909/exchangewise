from datetime import timedelta

from apps.accounting.models import (
    Account,
    JournalEntryLine,
)

from apps.accounting.services.balances import LEDGER_STATUSES

from apps.currencies.models import Currency

from apps.treasury.models import CashTransaction

from django.db.models import Count, Sum

from apps.accounting.services.daily_reports import (
    get_daily_financial_report,
)

from apps.exchange.models import ExchangeTransaction

from apps.remittances.models import Remittance



from decimal import Decimal, localcontext

from django.db.models import Q

from apps.accounting.services.balances import (
    get_balance_accounts_queryset,
)

from apps.treasury.models import CashSession


ZERO = Decimal("0")


def get_financial_summary(*, business_date):

    """
    Return currency-separated daily financial summaries.

    Reuse the existing accounting reporting service.
    Cash values represent ledger balances, not physical
    cash counts.
    """

    report = get_daily_financial_report(
        report_date=business_date,
        include_empty=True,
    )

    currencies = []

    for currency in report["currencies"]:

        currencies.append({

            "currency": currency["currency"],

            "currency_name": currency["currency_name"],

            "currency_is_active": currency[
                "currency_is_active"
            ],

            "decimal_places": currency["decimal_places"],

            "opening_cash": currency["opening_cash"],

            "cash_debit": currency["cash_debit"],

            "cash_credit": currency["cash_credit"],

            "net_cash_movement": currency[
                "net_cash_movement"
            ],

            "closing_cash": currency["closing_cash"],

            "total_revenue": currency["total_revenue"],

            "total_expenses": currency["total_expenses"],

            "net_profit": currency["net_profit"],

            "is_balanced": currency["is_balanced"],
        })

    return {

        "currency_count": len(currencies),

        "is_balanced": report["is_balanced"],

        "currencies": currencies,
    }


def get_exchange_activity(*, business_date):

    """
    Summarize exchange transactions for the business date.

    Amounts remain separated by currency pair and
    transaction direction.
    """

    transactions = ExchangeTransaction.objects.filter(
        business_date=business_date,
    )

    rows = list(

        transactions.values(

            "transaction_type",

            "base_currency__code",

            "quote_currency__code",
        )

        .annotate(

            transaction_count=Count("id"),

            total_base_amount=Sum("base_amount"),

            total_quote_amount=Sum("quote_amount"),
        )

        .order_by(

            "base_currency__code",

            "quote_currency__code",

            "transaction_type",
        )
    )

    buy_count = 0

    sell_count = 0

    currency_pairs = []

    for row in rows:

        count = row["transaction_count"]

        if (
            row["transaction_type"]
            == ExchangeTransaction.TransactionType.BUY
        ):

            buy_count += count

        elif (
            row["transaction_type"]
            == ExchangeTransaction.TransactionType.SELL
        ):

            sell_count += count

        currency_pairs.append({

            "transaction_type": row["transaction_type"],

            "base_currency": row["base_currency__code"],

            "quote_currency": row["quote_currency__code"],

            "transaction_count": count,

            "total_base_amount": row["total_base_amount"],

            "total_quote_amount": row["total_quote_amount"],
        })

    return {

        "transaction_count": buy_count + sell_count,

        "buy_count": buy_count,

        "sell_count": sell_count,

        "currency_pairs": currency_pairs,
    }


def get_remittance_activity(*, business_date):

    """
    Summarize today's remittance registrations and the
    currently outstanding remittance backlog.

    Daily registrations are grouped by their current status.
    This is not a historical remittance status report.
    """

    daily_rows = list(

        Remittance.objects.filter(
            business_date=business_date,
        )

        .values(

            "currency__code",

            "direction",

            "status",
        )

        .annotate(

            remittance_count=Count("id"),

            total_amount=Sum("amount"),
        )

        .order_by(

            "currency__code",

            "direction",

            "status",
        )
    )

    pending_rows = list(

        Remittance.objects.filter(

            business_date__lte=business_date,

            status=Remittance.Status.PENDING,
        )

        .values(

            "currency__code",

            "direction",
        )

        .annotate(

            remittance_count=Count("id"),

            total_amount=Sum("amount"),
        )

        .order_by(

            "currency__code",

            "direction",
        )
    )

    daily_activity = [

        {

            "currency": row["currency__code"],

            "direction": row["direction"],

            "status": row["status"],

            "remittance_count": row["remittance_count"],

            "total_amount": row["total_amount"],
        }

        for row in daily_rows
    ]

    outstanding = [

        {

            "currency": row["currency__code"],

            "direction": row["direction"],

            "remittance_count": row["remittance_count"],

            "total_amount": row["total_amount"],
        }

        for row in pending_rows
    ]

    return {

        "daily_registration_count": sum(
            row["remittance_count"]
            for row in daily_activity
        ),

        "outstanding_count": sum(
            row["remittance_count"]
            for row in outstanding
        ),

        "daily_activity": daily_activity,

        "outstanding": outstanding,
    }

def get_treasury_summary(*, business_date):

    """
    Return ledger balances for mapped cash register accounts.

    Inactive accounts are included because historical
    financial balances must not disappear.
    """

    accounts = (

        get_balance_accounts_queryset(
            as_of=business_date,
        )

        .filter(
            cash_register_account__isnull=False,
        )

        .values(

            "id",

            "currency__code",

            "ledger_total_debit",

            "ledger_total_credit",
        )

        .order_by("currency__code", "id")
    )

    balances = {}

    with localcontext() as context:

        context.prec = 50

        for account in accounts:

            currency = account["currency__code"]

            summary = balances.setdefault(

                currency,

                {

                    "currency": currency,

                    "account_count": 0,

                    "balance": ZERO,
                },
            )

            debit = account["ledger_total_debit"] or ZERO

            credit = account["ledger_total_credit"] or ZERO

            summary["account_count"] += 1

            summary["balance"] += debit - credit

    open_sessions = CashSession.objects.filter(

        status=CashSession.Status.OPEN,

        business_date__lte=business_date,
    )

    today_sessions = CashSession.objects.filter(
        business_date=business_date,
    )

    sessions = today_sessions.aggregate(

        open_count=Count(
            "id",
            filter=Q(status=CashSession.Status.OPEN),
        ),

        closed_count=Count(
            "id",
            filter=Q(status=CashSession.Status.CLOSED),
        ),
    )

    return {

        "open_session_count": open_sessions.count(),

        "today_open_session_count": sessions["open_count"],

        "today_closed_session_count": sessions["closed_count"],

        "earlier_open_session_count": open_sessions.filter(
            business_date__lt=business_date,
        ).count(),

        "currencies": list(balances.values()),
    }


def get_counterparty_balances(
    *,
    business_date,
    receivable_relation,
    payable_relation,
):

    """
    Summarize mapped counterparty ledger balances.

    Receivables and payables remain separate.

    Net balance = receivables - payables.
    """

    accounts = (

        get_balance_accounts_queryset(
            as_of=business_date,
        )

        .filter(

            Q(**{
                f"{receivable_relation}__isnull": False,
            })

            | Q(**{
                f"{payable_relation}__isnull": False,
            })
        )

        .values(

            "id",

            "currency__code",

            f"{receivable_relation}__id",

            f"{payable_relation}__id",

            "ledger_total_debit",

            "ledger_total_credit",
        )

        .order_by("currency__code", "id")
    )

    balances = {}

    with localcontext() as context:

        context.prec = 50

        for account in accounts:

            currency = account["currency__code"]

            summary = balances.setdefault(

                currency,

                {

                    "currency": currency,

                    "receivable_account_count": 0,

                    "payable_account_count": 0,

                    "total_receivable": ZERO,

                    "total_payable": ZERO,

                    "net_balance": ZERO,
                },
            )

            debit = account["ledger_total_debit"] or ZERO

            credit = account["ledger_total_credit"] or ZERO

            if account[f"{receivable_relation}__id"] is not None:

                summary["total_receivable"] += debit - credit

                summary["receivable_account_count"] += 1

            if account[f"{payable_relation}__id"] is not None:

                summary["total_payable"] += credit - debit

                summary["payable_account_count"] += 1

        for summary in balances.values():

            summary["net_balance"] = (

                summary["total_receivable"]

                - summary["total_payable"]
            )

    return {

        "currency_count": len(balances),

        "currencies": list(balances.values()),
    }


def get_customer_summary(*, business_date):

    return get_counterparty_balances(

        business_date=business_date,

        receivable_relation="customer_receivable",

        payable_relation="customer_payable",
    )


def get_partner_summary(*, business_date):

    return get_counterparty_balances(

        business_date=business_date,

        receivable_relation="partner_receivable",

        payable_relation="partner_payable",
    )

def get_recent_exchange_activity(*, business_date):

    return list(

        ExchangeTransaction.objects.filter(
            business_date__lte=business_date,
        )

        .values(

            "id",
            "reference",
            "transaction_type",
            "business_date",
            "created_at",
            "base_currency__code",
            "quote_currency__code",
            "base_amount",
            "quote_amount",
        )

        .order_by(
            "-business_date",
            "-created_at",
            "-id",
        )[:10]
    )


def get_recent_remittance_activity(*, business_date):

    return list(

        Remittance.objects.filter(
            business_date__lte=business_date,
        )

        .values(

            "id",
            "reference",
            "number",
            "direction",
            "status",
            "currency__code",
            "amount",
            "business_date",
            "created_at",
        )

        .order_by(
            "-business_date",
            "-created_at",
            "-id",
        )[:10]
    )


def get_recent_treasury_activity(*, business_date):

    return list(

        CashTransaction.objects.filter(
            transaction_date__lte=business_date,
        )

        .values(

            "id",
            "reference",
            "transaction_type",
            "currency__code",
            "amount",
            "transaction_date",
            "created_at",
        )

        .order_by(
            "-transaction_date",
            "-created_at",
            "-id",
        )[:10]
    )


def get_financial_trend(*, business_date):

    """
    Return seven consecutive business dates ending
    on the selected business date.

    Revenue and expenses are calculated using ledger
    movements, including effective reversal entries.

    Currencies are never combined.
    """

    date_from = business_date - timedelta(days=6)

    dates = [

        date_from + timedelta(days=offset)

        for offset in range(7)
    ]

    currencies = Currency.objects.order_by("code")

    reports = {

        currency.code: {

            "currency": currency.code,

            "currency_name": currency.name_en,

            "currency_is_active": currency.is_active,

            "days": {

                day: {

                    "date": day,

                    "total_revenue": ZERO,

                    "total_expenses": ZERO,

                    "net_profit": ZERO,
                }

                for day in dates
            },
        }

        for currency in currencies
    }

    rows = (

        JournalEntryLine.objects.filter(

            journal_entry__status__in=LEDGER_STATUSES,

            journal_entry__entry_date__range=(
                date_from,
                business_date,
            ),

            account__is_postable=True,

            account__account_type__in=(

                Account.AccountType.REVENUE,

                Account.AccountType.EXPENSE,
            ),
        )

        .values(

            "journal_entry__entry_date",

            "account__currency__code",

            "account__account_type",
        )

        .annotate(

            total_debit=Sum("debit"),

            total_credit=Sum("credit"),
        )

        .order_by(

            "account__currency__code",

            "journal_entry__entry_date",

            "account__account_type",
        )
    )

    with localcontext() as context:

        context.prec = 50

        for row in rows:

            currency = row["account__currency__code"]

            day = row["journal_entry__entry_date"]

            summary = reports[currency]["days"][day]

            debit = row["total_debit"] or ZERO

            credit = row["total_credit"] or ZERO

            if (
                row["account__account_type"]
                == Account.AccountType.REVENUE
            ):

                summary["total_revenue"] += credit - debit

            else:

                summary["total_expenses"] += debit - credit

        for report in reports.values():

            for summary in report["days"].values():

                summary["net_profit"] = (

                    summary["total_revenue"]

                    - summary["total_expenses"]
                )

            report["days"] = list(
                report["days"].values(),
            )

    return {

        "date_from": date_from,

        "date_to": business_date,

        "day_count": 7,

        "currency_count": len(reports),

        "currencies": list(reports.values()),
    }
