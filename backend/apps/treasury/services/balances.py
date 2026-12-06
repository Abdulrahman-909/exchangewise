from datetime import timedelta
from decimal import Decimal, localcontext

from django.db.models import Q, Sum

from apps.accounting.services.balances import (
    get_balance_accounts_queryset,
    build_account_balance_result,
    validate_balance_account,
)

from apps.accounting.services.exceptions import (
    AccountingError,
)

from ..models import (
    CashRegister,
    CashRegisterAccount,
    CashSession,
    CashTransaction,
)

from .exceptions import (
    TreasuryValidationError,
    TreasuryAccountingError,
    CashRegisterNotFoundError,
    RegisterAccountNotFoundError,
    CashSessionNotFoundError,
    InvalidRegisterAccountError,
)

from .validators import (
    validate_view_user,
    validate_positive_id,
    validate_business_date,
)


def validate_as_of(as_of):

    if as_of is None:
        return None

    return validate_business_date(as_of)


def validate_include_inactive(include_inactive):

    if type(include_inactive) is not bool:

        raise TreasuryValidationError(
            "include_inactive must be a boolean."
        )

    return include_inactive


def get_balance_mappings_queryset(
    *,
    include_inactive=False,
):

    validate_include_inactive(include_inactive)

    queryset = (
        CashRegisterAccount.objects
        .select_related(
            "register",
            "currency",
            "account",
        )
    )

    if not include_inactive:

        queryset = queryset.filter(
            is_active=True,
            register__is_active=True,
            currency__is_active=True,
            account__is_active=True,
        )

    return queryset.order_by(
        "register__code",
        "currency__code",
        "pk",
    )


def build_register_balance_result(
    *,
    mapping,
    account,
    as_of=None,
):

    try:

        validate_balance_account(account)

        totals = build_account_balance_result(
            account=account,
            as_of=as_of,
        )

    except AccountingError as exc:

        raise TreasuryAccountingError(
            str(exc)
        ) from exc

    if (
        account.account_type != "asset"
        or account.currency_id != mapping.currency_id
    ):

        raise TreasuryAccountingError(
            "Invalid cash register ledger account."
        )

    return {
        "register_id": mapping.register_id,
        "register_code": mapping.register.code,
        "register_name": mapping.register.name_en,

        "register_account_id": mapping.pk,

        "account_id": account.pk,
        "account_code": account.code,
        "account_name": account.name_en,

        "currency_id": mapping.currency_id,
        "currency": mapping.currency.code,

        "total_debit": totals["total_debit"],
        "total_credit": totals["total_credit"],
        "balance": totals["balance"],

        "is_active": (
            mapping.is_active
            and mapping.register.is_active
            and mapping.currency.is_active
            and account.is_active
        ),

        "as_of": as_of,
    }


def build_register_balances(
    *,
    mappings,
    as_of=None,
):

    mappings = list(mappings)

    if not mappings:
        return []

    account_ids = [
        mapping.account_id
        for mapping in mappings
    ]

    try:

        accounts = {
            account.pk: account
            for account in (
                get_balance_accounts_queryset(
                    as_of=as_of,
                )
                .filter(pk__in=account_ids)
            )
        }

    except AccountingError as exc:

        raise TreasuryAccountingError(
            str(exc)
        ) from exc

    results = []

    for mapping in mappings:

        account = accounts.get(
            mapping.account_id
        )

        if account is None:

            raise TreasuryAccountingError(
                "Cash register ledger account "
                "does not exist."
            )

        results.append(
            build_register_balance_result(
                mapping=mapping,
                account=account,
                as_of=as_of,
            )
        )

    return results


def get_register_account_balance(
    *,
    user,
    register_account_id,
    as_of=None,
):

    validate_view_user(user)

    register_account_id = validate_positive_id(
        register_account_id,
        field_name="Register account ID",
    )

    as_of = validate_as_of(as_of)

    try:

        mapping = (
            get_balance_mappings_queryset(
                include_inactive=True,
            )
            .get(pk=register_account_id)
        )

    except CashRegisterAccount.DoesNotExist as exc:

        raise RegisterAccountNotFoundError(
            "Register account does not exist."
        ) from exc

    results = build_register_balances(
        mappings=[mapping],
        as_of=as_of,
    )

    return results[0]


def get_register_balances(
    *,
    user,
    register_id,
    as_of=None,
    include_inactive=False,
):

    validate_view_user(user)

    register_id = validate_positive_id(
        register_id,
        field_name="Register ID",
    )

    as_of = validate_as_of(as_of)

    validate_include_inactive(include_inactive)

    if not CashRegister.objects.filter(
        pk=register_id,
    ).exists():

        raise CashRegisterNotFoundError(
            "Cash register does not exist."
        )

    mappings = (
        get_balance_mappings_queryset(
            include_inactive=include_inactive,
        )
        .filter(register_id=register_id)
    )

    return build_register_balances(
        mappings=mappings,
        as_of=as_of,
    )


def get_all_register_balances(
    *,
    user,
    currency_id=None,
    as_of=None,
    include_inactive=False,
):

    validate_view_user(user)

    as_of = validate_as_of(as_of)

    mappings = get_balance_mappings_queryset(
        include_inactive=include_inactive,
    )

    if currency_id is not None:

        currency_id = validate_positive_id(
            currency_id,
            field_name="Currency ID",
        )

        mappings = mappings.filter(
            currency_id=currency_id,
        )

    return build_register_balances(
        mappings=mappings,
        as_of=as_of,
    )



def get_session_balance(
    *,
    user,
    session_id,
    register_account_id,
):

    validate_view_user(user)

    session_id = validate_positive_id(
        session_id,
        field_name="Session ID",
    )

    register_account_id = validate_positive_id(
        register_account_id,
        field_name="Register account ID",
    )

    try:

        session = (
            CashSession.objects
            .select_related("register")
            .get(pk=session_id)
        )

    except CashSession.DoesNotExist as exc:

        raise CashSessionNotFoundError(
            "Cash session does not exist."
        ) from exc

    try:

        mapping = (
            get_balance_mappings_queryset(
                include_inactive=True,
            )
            .get(pk=register_account_id)
        )

    except CashRegisterAccount.DoesNotExist as exc:

        raise RegisterAccountNotFoundError(
            "Register account does not exist."
        ) from exc

    if mapping.register_id != session.register_id:

        raise InvalidRegisterAccountError(
            "Register account does not belong "
            "to this cash session."
        )

    opening_date = (
        session.business_date - timedelta(days=1)
    )

    opening = get_register_account_balance(
        user=user,
        register_account_id=mapping.pk,
        as_of=opening_date,
    )

    incoming = Q(
        destination_session_id=session.pk,
        destination_account_id=mapping.pk,
    )

    outgoing = Q(
        source_session_id=session.pk,
        source_account_id=mapping.pk,
    )

    totals = (
        CashTransaction.objects
        .filter(incoming | outgoing)
        .aggregate(
            cash_in=Sum(
                "amount",
                filter=(
                    incoming
                    & Q(transaction_type="cash_in")
                ),
            ),
            cash_out=Sum(
                "amount",
                filter=(
                    outgoing
                    & Q(transaction_type="cash_out")
                ),
            ),
            transfer_in=Sum(
                "amount",
                filter=(
                    incoming
                    & Q(transaction_type="transfer")
                ),
            ),
            transfer_out=Sum(
                "amount",
                filter=(
                    outgoing
                    & Q(transaction_type="transfer")
                ),
            ),
        )
    )

    zero = Decimal("0")

    cash_in = totals["cash_in"] or zero
    cash_out = totals["cash_out"] or zero
    transfer_in = totals["transfer_in"] or zero
    transfer_out = totals["transfer_out"] or zero

    with localcontext() as context:

        context.prec = 50

        total_in = cash_in + transfer_in
        total_out = cash_out + transfer_out

        net_movement = total_in - total_out

        expected_balance = (
            opening["balance"] + net_movement
        )

    return {
        "session_id": session.pk,
        "session_status": session.status,
        "business_date": session.business_date,

        "register_id": mapping.register_id,
        "register_code": mapping.register.code,

        "register_account_id": mapping.pk,
        "account_id": mapping.account_id,

        "currency_id": mapping.currency_id,
        "currency": mapping.currency.code,

        "opening_balance": opening["balance"],

        "cash_in": cash_in,
        "cash_out": cash_out,

        "transfer_in": transfer_in,
        "transfer_out": transfer_out,

        "total_in": total_in,
        "total_out": total_out,

        "net_movement": net_movement,
        "expected_balance": expected_balance,
    }
