from decimal import localcontext

from apps.accounting.services.balances import (
    get_balance_accounts_queryset,
    build_account_balance_result,
)
from apps.partners.models import PartnerAccount

from .exceptions import PartnerNotFoundError


def get_partner_account_balance(
    *,
    partner_account_id,
    as_of=None,
):

    mapping = (
        PartnerAccount.objects
        .select_related("partner", "currency")
        .filter(pk=partner_account_id)
        .first()
    )

    if mapping is None:
        raise PartnerNotFoundError(
            "Partner account does not exist."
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
        "partner_account_id": mapping.pk,
        "partner_id": mapping.partner_id,
        "partner_code": mapping.partner.code,
        "partner_name": mapping.partner.name,
        "currency": mapping.currency.code,
        "receivable": receivable,
        "payable": payable,
        "net_balance": net_balance,
        "balance_type": balance_type,
        "as_of": as_of,
    }
