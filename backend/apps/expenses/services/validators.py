from apps.treasury.services.registers import (
    lock_management_user,
)

from apps.treasury.services.exceptions import (
    TreasuryPermissionError,
)

from .exceptions import (
    ExpensePermissionError,
    ExpenseValidationError,
)


def lock_manager(user):

    try:

        return lock_management_user(user)

    except TreasuryPermissionError as exc:

        raise ExpensePermissionError(str(exc)) from exc


def positive_id(value, field_name):

    if type(value) is not int or value <= 0:

        raise ExpenseValidationError(
            f"{field_name} must be a positive integer."
        )

    return value


def validate_text(
    value,
    field_name,
    max_length,
    required=True,
):

    if not isinstance(value, str):

        raise ExpenseValidationError(
            f"{field_name} must be a string."
        )

    value = value.strip()

    if required and not value:

        raise ExpenseValidationError(
            f"{field_name} is required."
        )

    if len(value) > max_length:

        raise ExpenseValidationError(
            f"{field_name} cannot exceed {max_length} characters."
        )

    return value
