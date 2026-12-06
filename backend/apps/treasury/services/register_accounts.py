from django.db import IntegrityError, transaction

from apps.accounting.models import (
    Account,
    JournalEntryLine,
)

from apps.currencies.models import Currency

from ..models import (
    CashRegister,
    CashRegisterAccount,
    CashSession,
)

from .exceptions import (
    TreasuryValidationError,
    CashRegisterNotFoundError,
    RegisterAccountNotFoundError,
    InvalidRegisterAccountError,
)

from .validators import (
    validate_positive_id,
    validate_view_user,
    validate_active_register,
    validate_active_register_account,
)

from .registers import lock_management_user


@transaction.atomic
def create_register_account(
    *,
    user,
    register_id,
    currency_id,
    account_id,
):

    lock_management_user(user)

    register_id = validate_positive_id(
        register_id,
        field_name="Register ID",
    )

    currency_id = validate_positive_id(
        currency_id,
        field_name="Currency ID",
    )

    account_id = validate_positive_id(
        account_id,
        field_name="Account ID",
    )

    try:

        register = (
            CashRegister.objects
            .select_for_update()
            .get(pk=register_id)
        )

    except CashRegister.DoesNotExist as exc:

        raise CashRegisterNotFoundError(
            "Cash register does not exist."
        ) from exc

    validate_active_register(register)

    if CashSession.objects.filter(
        register_id=register.pk,
        status=CashSession.Status.OPEN,
    ).exists():

        raise InvalidRegisterAccountError(
            "Register currency configuration cannot "
            "change during an open session."
        )

    try:

        account = (
            Account.objects
            .select_for_update()
            .get(pk=account_id)
        )

    except Account.DoesNotExist as exc:

        raise InvalidRegisterAccountError(
            "Accounting account does not exist."
        ) from exc

    try:

        currency = (
            Currency.objects
            .select_for_update()
            .get(pk=currency_id)
        )

    except Currency.DoesNotExist as exc:

        raise InvalidRegisterAccountError(
            "Currency does not exist."
        ) from exc

    if not account.is_active:

        raise InvalidRegisterAccountError(
            "The accounting account is inactive."
        )

    if not account.is_postable:

        raise InvalidRegisterAccountError(
            "The accounting account must be postable."
        )

    if account.account_type != "asset":

        raise InvalidRegisterAccountError(
            "The accounting account must be an asset."
        )

    if not currency.is_active:

        raise InvalidRegisterAccountError(
            "The currency is inactive."
        )

    if account.currency_id != currency.pk:

        raise InvalidRegisterAccountError(
            "Register account currency mismatch."
        )

    if CashRegisterAccount.objects.filter(
        register_id=register.pk,
        currency_id=currency.pk,
    ).exists():

        raise InvalidRegisterAccountError(
            "This register already has an account "
            "for the selected currency."
        )

    if CashRegisterAccount.objects.filter(
        account_id=account.pk,
    ).exists():

        raise InvalidRegisterAccountError(
            "The accounting account is already mapped."
        )

    if JournalEntryLine.objects.filter(
        account_id=account.pk,
        journal_entry__status__in=(
            "posted",
            "reversed",
        ),
    ).exists():

        raise InvalidRegisterAccountError(
            "Accounts with finalized journal history "
            "cannot be mapped to cash registers."
        )

    try:

        with transaction.atomic():

            mapping = CashRegisterAccount.objects.create(
                register=register,
                currency=currency,
                account=account,
                is_active=True,
            )

    except IntegrityError as exc:

        if CashRegisterAccount.objects.filter(
            register_id=register.pk,
            currency_id=currency.pk,
        ).exists():

            raise InvalidRegisterAccountError(
                "This register already has an account "
                "for the selected currency."
            ) from exc

        if CashRegisterAccount.objects.filter(
            account_id=account.pk,
        ).exists():

            raise InvalidRegisterAccountError(
                "The accounting account is already mapped."
            ) from exc

        raise

    return validate_active_register_account(mapping)


def get_register_account(
    *,
    user,
    register_account_id,
):

    validate_view_user(user)

    register_account_id = validate_positive_id(
        register_account_id,
        field_name="Register account ID",
    )

    try:

        return (
            CashRegisterAccount.objects
            .select_related(
                "register",
                "currency",
                "account",
            )
            .get(pk=register_account_id)
        )

    except CashRegisterAccount.DoesNotExist as exc:

        raise RegisterAccountNotFoundError(
            "Register account does not exist."
        ) from exc


def list_register_accounts(
    *,
    user,
    register_id=None,
    currency_id=None,
    include_inactive=False,
):

    validate_view_user(user)

    if type(include_inactive) is not bool:

        raise TreasuryValidationError(
            "include_inactive must be a boolean."
        )

    queryset = (
        CashRegisterAccount.objects
        .select_related(
            "register",
            "currency",
            "account",
        )
    )

    if register_id is not None:

        register_id = validate_positive_id(
            register_id,
            field_name="Register ID",
        )

        queryset = queryset.filter(
            register_id=register_id,
        )

    if currency_id is not None:

        currency_id = validate_positive_id(
            currency_id,
            field_name="Currency ID",
        )

        queryset = queryset.filter(
            currency_id=currency_id,
        )

    if not include_inactive:

        queryset = queryset.filter(
            is_active=True,
            register__is_active=True,
            currency__is_active=True,
            account__is_active=True,
        )

    return list(
        queryset.order_by(
            "register__code",
            "currency__code",
            "pk",
        )
    )
