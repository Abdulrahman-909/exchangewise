from django.db import transaction

from apps.accounting.models import Account
from apps.currencies.models import Currency
from apps.partners.models import Partner, PartnerAccount

from .management import validate_management_user
from .exceptions import (
    PartnerNotFoundError,
    PartnerValidationError,
    PartnerConflictError,
)


@transaction.atomic
def create_partner_account(
    *,
    user,
    partner_id,
    currency_id,
):

    user = validate_management_user(user)

    for value in (partner_id, currency_id):
        if type(value) is not int or value <= 0:
            raise PartnerValidationError(
                "Invalid identifier."
            )

    partner = (
        Partner.objects.select_for_update()
        .filter(pk=partner_id)
        .first()
    )

    if partner is None:
        raise PartnerNotFoundError(
            "Partner does not exist."
        )

    if not partner.is_active:
        raise PartnerValidationError(
            "Partner is inactive."
        )

    currency = (
        Currency.objects.select_for_update()
        .filter(pk=currency_id)
        .first()
    )

    if currency is None or not currency.is_active:
        raise PartnerValidationError(
            "An active currency is required."
        )

    existing = PartnerAccount.objects.filter(
        partner=partner,
        currency=currency,
    ).first()

    if existing:
        raise PartnerConflictError(
            "Partner already has this currency account."
        )

    groups = {
        account.code: account
        for account in Account.objects.select_for_update()
        .filter(code__in=["1200", "2200"])
        .order_by("id")
    }

    for code, account_type in (
        ("1200", "asset"),
        ("2200", "liability"),
    ):
        group = groups.get(code)

        if (
            group is None
            or group.is_postable
            or not group.is_active
            or not group.is_system
            or group.account_type != account_type
            or group.currency_id is not None
        ):
            raise PartnerValidationError(
                "Invalid accounting group configuration."
            )

    suffix = f"{currency.code}-{partner.code}"

    receivable_code = f"1200-{suffix}"
    payable_code = f"2200-{suffix}"

    if Account.objects.filter(
        code__in=[receivable_code, payable_code]
    ).exists():
        raise PartnerConflictError(
            "Dedicated ledger account already exists."
        )

    receivable = Account.objects.create(
        code=receivable_code,
        name_en=f"Partner Receivable - {suffix}",
        name_fa=f"Partner Receivable - {suffix}",
        account_type=Account.AccountType.ASSET,
        currency=currency,
        parent=groups["1200"],
        is_postable=True,
        is_system=True,
        is_active=True,
    )

    payable = Account.objects.create(
        code=payable_code,
        name_en=f"Partner Payable - {suffix}",
        name_fa=f"Partner Payable - {suffix}",
        account_type=Account.AccountType.LIABILITY,
        currency=currency,
        parent=groups["2200"],
        is_postable=True,
        is_system=True,
        is_active=True,
    )

    return PartnerAccount.objects.create(
        partner=partner,
        currency=currency,
        receivable_account=receivable,
        payable_account=payable,
        created_by=user,
    )
