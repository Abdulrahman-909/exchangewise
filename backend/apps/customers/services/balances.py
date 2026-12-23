from decimal import localcontext

from apps.accounting.services.balances import (
    get_balance_accounts_queryset,
    build_account_balance_result,
)
from apps.customers.models import CustomerAccount

from .exceptions import CustomerNotFoundError


def get_customer_account_balance(
    *,
    customer_account_id,
    as_of=None,
):

    mapping = (
        CustomerAccount.objects
        .select_related("customer", "currency")
        .filter(pk=customer_account_id)
        .first()
    )

    if mapping is None:
        raise CustomerNotFoundError(
            "Customer account does not exist."
        )

    accounts = {
        account.pk: account
        for account in get_balance_accounts_queryset(
            as_of=as_of
        ).filter(
            pk__in=[
                mapping.receivable_account_id,
                mapping.payable_account_id,
            ]
        )
    }

    receivable = build_account_balance_result(
        account=accounts[mapping.receivable_account_id],
        as_of=as_of,
    )["balance"]

    payable = build_account_balance_result(
        account=accounts[mapping.payable_account_id],
        as_of=as_of,
    )["balance"]

    with localcontext() as context:
        context.prec = 50
        net_balance = receivable - payable

    if net_balance > 0:
        balance_type = "receivable"
    elif net_balance < 0:
        balance_type = "payable"
    else:
        balance_type = "balanced"

    return {
        "customer_account_id": mapping.pk,
        "customer_id": mapping.customer_id,
        "customer_code": mapping.customer.code,
        "customer_name": mapping.customer.name,
        "currency": mapping.currency.code,
        "receivable": receivable,
        "payable": payable,
        "net_balance": net_balance,
        "balance_type": balance_type,
        "as_of": as_of,
    }
