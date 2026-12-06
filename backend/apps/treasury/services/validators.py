from datetime import date, datetime
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.utils import timezone

from apps.accounting.services.validators import validate_amount
from apps.accounting.services.exceptions import AccountingError

from .exceptions import (
    TreasuryPermissionError,
    TreasuryValidationError,
    InvalidCashAmountError,
    InvalidCashRegisterError,
    InactiveCashRegisterError,
    InvalidRegisterAccountError,
    InvalidCashSessionError,
    SessionNotOpenError,
)


User = get_user_model()


MANAGEMENT_ROLES = (
    User.Role.OWNER,
    User.Role.MANAGER,
)


OPERATION_ROLES = (
    User.Role.OWNER,
    User.Role.MANAGER,
    User.Role.CASHIER,
)


VIEW_ROLES = (
    User.Role.OWNER,
    User.Role.MANAGER,
    User.Role.ACCOUNTANT,
    User.Role.CASHIER,
)


def validate_treasury_user(user, *, allowed_roles):

    if (
        user is None
        or not getattr(user, "is_authenticated", False)
        or not getattr(user, "is_active", False)
        or not getattr(user, "pk", None)
    ):

        raise TreasuryPermissionError(
            "An active authenticated user is required."
        )

    if user.role not in allowed_roles:

        raise TreasuryPermissionError(
            "The user cannot perform this treasury operation."
        )

    return user


def validate_management_user(user):

    return validate_treasury_user(
        user,
        allowed_roles=MANAGEMENT_ROLES,
    )


def validate_operation_user(user):

    return validate_treasury_user(
        user,
        allowed_roles=OPERATION_ROLES,
    )


def validate_view_user(user):

    return validate_treasury_user(
        user,
        allowed_roles=VIEW_ROLES,
    )


def validate_positive_id(value, *, field_name="ID"):

    if type(value) is not int or value <= 0:

        raise TreasuryValidationError(
            f"{field_name} must be a positive integer."
        )

    return value


def validate_business_date(value=None):

    if value is None:

        value = timezone.localdate()

    if (
        not isinstance(value, date)
        or isinstance(value, datetime)
    ):

        raise TreasuryValidationError(
            "A valid business date is required."
        )

    if value > timezone.localdate():

        raise TreasuryValidationError(
            "Business date cannot be in the future."
        )

    return value


def validate_text(
    value,
    *,
    field_name,
    max_length,
    required=True,
):

    if not isinstance(value, str):

        raise TreasuryValidationError(
            f"{field_name} must be a string."
        )

    value = value.strip()

    if required and not value:

        raise TreasuryValidationError(
            f"{field_name} is required."
        )

    if len(value) > max_length:

        raise TreasuryValidationError(
            f"{field_name} cannot exceed "
            f"{max_length} characters."
        )

    return value


def validate_cash_amount(
    amount,
    currency,
    *,
    allow_zero=False,
):

    try:

        amount = validate_amount(
            amount,
            currency,
        )

    except AccountingError as exc:

        raise InvalidCashAmountError(
            str(exc)
        ) from exc

    if not allow_zero and amount <= Decimal("0"):

        raise InvalidCashAmountError(
            "Cash amount must be greater than zero."
        )

    return amount


def validate_active_register(register):

    if register is None or not register.pk:

        raise InvalidCashRegisterError(
            "A valid cash register is required."
        )

    if not register.is_active:

        raise InactiveCashRegisterError(
            "The cash register is inactive."
        )

    return register


def validate_active_register_account(mapping):

    if mapping is None or not mapping.pk:

        raise InvalidRegisterAccountError(
            "A valid register account is required."
        )

    if not mapping.is_active:

        raise InvalidRegisterAccountError(
            "The register account is inactive."
        )

    validate_active_register(mapping.register)

    account = mapping.account
    currency = mapping.currency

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

    if account.currency_id != mapping.currency_id:

        raise InvalidRegisterAccountError(
            "Register account currency mismatch."
        )

    if not currency.is_active:

        raise InvalidRegisterAccountError(
            "The currency is inactive."
        )

    return mapping


def validate_open_session(
    session,
    *,
    register_id=None,
    business_date=None,
):

    if session is None or not session.pk:

        raise InvalidCashSessionError(
            "A valid cash session is required."
        )

    if session.status != "open":

        raise SessionNotOpenError(
            "The cash session is not open."
        )

    validate_active_register(session.register)

    if (
        register_id is not None
        and session.register_id != register_id
    ):

        raise InvalidCashSessionError(
            "Cash session register mismatch."
        )

    if (
        business_date is not None
        and session.business_date != business_date
    ):

        raise InvalidCashSessionError(
            "Cash session business date mismatch."
        )

    return session
