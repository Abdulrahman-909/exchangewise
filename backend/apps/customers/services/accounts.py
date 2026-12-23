from django.db import transaction

from apps.accounting.models import Account
from apps.currencies.models import Currency
from apps.customers.models import Customer, CustomerAccount

from .management import validate_management_user
from .exceptions import (
    CustomerNotFoundError,
    CustomerValidationError,
    CustomerConflictError,
)


@transaction.atomic
def create_customer_account(
    *,
    user,
    customer_id,
    currency_id,
):

    user = validate_management_user(user)

    for value in (customer_id, currency_id):
        if type(value) is not int or value <= 0:
            raise CustomerValidationError(
                "Invalid identifier."
            )

    customer = (
        Customer.objects.select_for_update()
        .filter(pk=customer_id)
        .first()
    )

    if customer is None:
        raise CustomerNotFoundError(
            "Customer does not exist."
        )

    if not customer.is_active:
        raise CustomerValidationError(
            "Customer is inactive."
        )

    currency = (
        Currency.objects.select_for_update()
        .filter(pk=currency_id)
        .first()
    )

    if currency is None or not currency.is_active:
        raise CustomerValidationError(
            "An active currency is required."
        )

    existing = CustomerAccount.objects.filter(
        customer=customer,
        currency=currency,
    ).first()

    if existing:
        raise CustomerConflictError(
            "Customer already has this currency account."
        )

    groups = {
        account.code: account
        for account in Account.objects.select_for_update()
        .filter(code__in=["1300", "2100"])
        .order_by("id")
    }

    for code, account_type in (
        ("1300", "asset"),
        ("2100", "liability"),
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
            raise CustomerValidationError(
                "Invalid accounting group configuration."
            )

    suffix = f"{currency.code}-{customer.code}"

    receivable_code = f"1300-{suffix}"
    payable_code = f"2100-{suffix}"

    if Account.objects.filter(
        code__in=[receivable_code, payable_code]
    ).exists():
        raise CustomerConflictError(
            "Dedicated ledger account already exists."
        )

    receivable = Account.objects.create(
        code=receivable_code,
        name_en=f"Customer Receivable - {suffix}",
        name_fa=f"Customer Receivable - {suffix}",
        account_type=Account.AccountType.ASSET,
        currency=currency,
        parent=groups["1300"],
        is_postable=True,
        is_system=True,
        is_active=True,
    )

    payable = Account.objects.create(
        code=payable_code,
        name_en=f"Customer Payable - {suffix}",
        name_fa=f"Customer Payable - {suffix}",
        account_type=Account.AccountType.LIABILITY,
        currency=currency,
        parent=groups["2100"],
        is_postable=True,
        is_system=True,
        is_active=True,
    )

    return CustomerAccount.objects.create(
        customer=customer,
        currency=currency,
        receivable_account=receivable,
        payable_account=payable,
        created_by=user,
    )
