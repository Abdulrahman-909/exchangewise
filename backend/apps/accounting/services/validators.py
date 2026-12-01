from collections import defaultdict
from decimal import Decimal, InvalidOperation, localcontext

from .exceptions import (
    AccountingPermissionError,
    CurrencyPrecisionError,
    InactiveAccountError,
    InvalidAccountError,
    InvalidAmountError,
    InvalidCurrencyError,
    InvalidJournalEntryError,
    NonPostableAccountError,
    UnbalancedEntryError,
)


ZERO = Decimal("0")

MAX_AMOUNT = Decimal("999999999999999999.999999")


def validate_account(account, *, require_active=True):

    if account is None or account.pk is None:
        raise InvalidAccountError(
            "A saved account is required."
        )

    if require_active and not account.is_active:
        raise InactiveAccountError(
            f"Account {account.code} is inactive."
        )

    if not account.is_postable:
        raise NonPostableAccountError(
            f"Account {account.code} is not postable."
        )

    if account.currency_id is None:
        raise InvalidCurrencyError(
            f"Account {account.code} has no currency."
        )

    if require_active and not account.currency.is_active:
        raise InvalidCurrencyError(
            f"Currency {account.currency.code} is inactive."
        )

    return account


def validate_amount(value, currency, *, require_active=True):

    if isinstance(value, (float, bool)):
        raise InvalidAmountError(
            "Float and boolean amounts are not allowed."
        )

    if not isinstance(value, (Decimal, str, int)):
        raise InvalidAmountError(
            "Unsupported amount type."
        )

    try:
        amount = Decimal(value)

    except (InvalidOperation, ValueError, TypeError):
        raise InvalidAmountError(
            "Invalid decimal amount."
        )

    if not amount.is_finite():
        raise InvalidAmountError(
            "Amount must be finite."
        )

    if amount < ZERO:
        raise InvalidAmountError(
            "Amount cannot be negative."
        )

    if amount > MAX_AMOUNT:
        raise InvalidAmountError(
            "Amount exceeds the maximum supported value."
        )

    if currency is None or (require_active and not currency.is_active):
        raise InvalidCurrencyError(
            "An active currency is required."
        )

    decimal_places = currency.decimal_places

    if not 0 <= decimal_places <= 6:
        raise InvalidCurrencyError(
            "Unsupported currency precision."
        )

    quantum = Decimal("1").scaleb(
        -decimal_places
    )

    with localcontext() as context:

        context.prec = 40

        rounded_amount = amount.quantize(quantum)

        if rounded_amount != amount:
            raise CurrencyPrecisionError(
                f"{currency.code} supports "
                f"{decimal_places} decimal places."
            )

    return rounded_amount


def validate_line(account, debit=ZERO, credit=ZERO, *, require_active=True):

    validate_account(account, require_active=require_active)

    debit = validate_amount(
        debit,
        account.currency,
        require_active=require_active,
    )

    credit = validate_amount(
        credit,
        account.currency,
        require_active=require_active,
    )

    if debit > ZERO and credit > ZERO:
        raise InvalidAmountError(
            "Debit and credit cannot both be positive."
        )

    if debit == ZERO and credit == ZERO:
        raise InvalidAmountError(
            "Debit and credit cannot both be zero."
        )

    return debit, credit


def validate_entry_balance(lines, *, require_active=True):

    lines = list(lines)

    if len(lines) < 2:
        raise InvalidJournalEntryError(
            "A journal entry requires at least two lines."
        )

    totals = defaultdict(
        lambda: {
            "debit": ZERO,
            "credit": ZERO,
        }
    )

    with localcontext() as context:

        context.prec = 50

        for line in lines:

            debit, credit = validate_line(
                account=line.account,
                debit=line.debit,
                credit=line.credit,
                require_active=require_active,
            )

            currency_code = line.account.currency.code

            totals[currency_code]["debit"] += debit

            totals[currency_code]["credit"] += credit

        for currency_code, amounts in totals.items():

            if amounts["debit"] != amounts["credit"]:

                raise UnbalancedEntryError(
                    f"Unbalanced entry for {currency_code}: "
                    f"Debit={amounts['debit']}, "
                    f"Credit={amounts['credit']}."
                )

    return dict(totals)


def validate_posting_user(user):

    if (
        user is None
        or not user.is_authenticated
        or not user.is_active
        or user.pk is None
    ):
        raise AccountingPermissionError(
            "An active authenticated user is required."
        )

    allowed_roles = {
        "owner",
        "manager",
        "accountant",
    }

    if user.role not in allowed_roles:
        raise AccountingPermissionError(
            "User cannot post journal entries."
        )

    return user
