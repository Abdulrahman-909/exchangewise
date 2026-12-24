from decimal import localcontext

from apps.accounting.models import Account

from .reports import (
    ZERO,
    get_trial_balance,
)


def empty_balance_sheet(trial):

    return {

        "currency": trial["currency"],

        "currency_name": trial["currency_name"],

        "currency_is_active": (
            trial["currency_is_active"]
        ),

        "decimal_places": trial["decimal_places"],

        "asset_accounts": [],

        "liability_accounts": [],

        "equity_accounts": [],

        "asset_account_count": 0,

        "liability_account_count": 0,

        "equity_account_count": 0,

        "total_assets": ZERO,

        "total_liabilities": ZERO,

        "recorded_equity": ZERO,

        "accumulated_revenue": ZERO,

        "accumulated_expenses": ZERO,

        "unclosed_earnings": ZERO,

        "total_equity": ZERO,

        "total_liabilities_and_equity": ZERO,

        "difference": ZERO,

        "is_balanced": True,
    }


def get_balance_sheet(
    *,
    as_of=None,
    currency_code=None,
    include_empty=False,
):

    """
    Generate a read-only balance sheet.

    All amounts come from the cumulative trial
    balance through the requested effective date.

    Assets use debit-normal balances.

    Liabilities and equity use credit-normal
    balances.

    Unclosed earnings are cumulative revenue
    minus cumulative expenses remaining in
    their respective ledger accounts.

    Existing posted equity balances are preserved.
    Earnings are not posted or transferred by
    this reporting service.

    Each currency is reported independently.
    """

    trial_balance = get_trial_balance(

        as_of=as_of,

        currency_code=currency_code,

        include_empty=include_empty,
    )

    reports = []

    with localcontext() as context:

        context.prec = 50

        for trial in trial_balance["currencies"]:

            report = empty_balance_sheet(
                trial,
            )

            for account in trial["accounts"]:

                debit_balance = account[
                    "debit_balance"
                ]

                credit_balance = account[
                    "credit_balance"
                ]

                account_type = account[
                    "account_type"
                ]

                net_debit = (

                    debit_balance

                    - credit_balance
                )

                net_credit = (

                    credit_balance

                    - debit_balance
                )

                if account_type in (

                    Account.AccountType.ASSET,

                    Account.AccountType.EXPENSE,

                ):

                    amount = net_debit

                else:

                    amount = net_credit

                row = {

                    "account_id": account["account_id"],

                    "account_code": account["account_code"],

                    "account_name": account["account_name"],

                    "account_type": account_type,

                    "normal_balance": (
                        account["normal_balance"]
                    ),

                    "amount": amount,
                }

                if account_type == Account.AccountType.ASSET:

                    report["asset_accounts"].append(
                        row,
                    )

                    report["total_assets"] += amount

                elif account_type == Account.AccountType.LIABILITY:

                    report["liability_accounts"].append(
                        row,
                    )

                    report["total_liabilities"] += amount

                elif account_type == Account.AccountType.EQUITY:

                    report["equity_accounts"].append(
                        row,
                    )

                    report["recorded_equity"] += amount

                elif account_type == Account.AccountType.REVENUE:

                    report["accumulated_revenue"] += amount

                elif account_type == Account.AccountType.EXPENSE:

                    report["accumulated_expenses"] += amount

            report["asset_account_count"] = len(

                report["asset_accounts"],
            )

            report["liability_account_count"] = len(

                report["liability_accounts"],
            )

            report["equity_account_count"] = len(

                report["equity_accounts"],
            )

            report["unclosed_earnings"] = (

                report["accumulated_revenue"]

                - report["accumulated_expenses"]
            )

            report["total_equity"] = (

                report["recorded_equity"]

                + report["unclosed_earnings"]
            )

            report["total_liabilities_and_equity"] = (

                report["total_liabilities"]

                + report["total_equity"]
            )

            report["difference"] = (

                report["total_assets"]

                - report["total_liabilities_and_equity"]
            )

            report["is_balanced"] = (

                trial["is_balanced"]

                and report["difference"] == ZERO
            )

            reports.append(
                report,
            )

    return {

        "report_type": "balance_sheet",

        "as_of": trial_balance["as_of"],

        "currency_code": currency_code,

        "include_empty": include_empty,

        "currency_count": len(reports),

        "is_balanced": all(

            report["is_balanced"]

            for report in reports
        ),

        "currencies": reports,
    }
