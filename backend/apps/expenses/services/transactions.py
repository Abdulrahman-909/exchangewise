from decimal import Decimal, InvalidOperation

from django.db import transaction
from django.utils import timezone

from apps.accounting.models import Account, JournalEntry
from apps.currencies.models import Currency

from apps.expenses.models import (
    IncomeExpenseCategory,
    IncomeExpenseTransaction,
)

from apps.treasury.models import (
    CashSession,
    CashRegisterAccount,
    CashTransaction,
)

from apps.treasury.services.transactions import (
    cash_in,
    cash_out,
    validate_transaction_reference,
)

from apps.treasury.services.idempotency import (
    lock_transaction_reference,
)

from apps.treasury.services.validators import (
    validate_cash_amount,
)

from apps.treasury.services.exceptions import TreasuryError

from .exceptions import (
    ExpenseValidationError,
    ExpenseConflictError,
    ExpenseNotFoundError,
)

from .validators import (
    lock_manager,
    positive_id,
    validate_text,
)


def decimal_amount(value):

    if isinstance(value, (bool, float)):

        raise ExpenseValidationError(
            "Floating-point and boolean amounts are not allowed."
        )

    if not isinstance(value, (Decimal, str, int)):

        raise ExpenseValidationError(
            "Invalid monetary amount type."
        )

    try:

        amount = Decimal(value)

    except (InvalidOperation, ValueError, TypeError) as exc:

        raise ExpenseValidationError(
            "Invalid monetary amount."
        ) from exc

    if (
        not amount.is_finite()
        or amount <= 0
        or amount >= Decimal("1000000000000000000")
    ):

        raise ExpenseValidationError(
            "Amount must be positive, finite and within the supported limit."
        )

    return amount


def get_counterpart_account(category, currency):

    if category.kind == IncomeExpenseCategory.Kind.INCOME:

        group = "4300"

        account_type = Account.AccountType.REVENUE

    else:

        group = "5100"

        account_type = Account.AccountType.EXPENSE

    account = Account.objects.filter(

        code=f"{group}-{currency.code}",

        parent__code=group,

        account_type=account_type,

        currency_id=currency.pk,

        is_active=True,

        is_postable=True,

        is_system=True,

    ).first()

    if account is None:

        raise ExpenseValidationError(
            "Required income or expense ledger account is not configured."
        )

    return account


@transaction.atomic
def _record_transaction(
    *,
    user,
    reference,
    category_id,
    currency_id,
    operation,
    amount,
    session_id,
    external_reference="",
    notes="",
    reversal_of_id=None,
):

    user = lock_manager(user)

    category_id = positive_id(
        category_id,
        "Category ID",
    )

    currency_id = positive_id(
        currency_id,
        "Currency ID",
    )

    session_id = positive_id(
        session_id,
        "Cash session ID",
    )

    if operation not in IncomeExpenseTransaction.Operation.values:

        raise ExpenseValidationError(
            "Invalid income or expense operation."
        )

    amount = decimal_amount(amount)

    external_reference = validate_text(

        external_reference,

        "External reference",

        100,

        required=False,
    )

    notes = validate_text(

        notes,

        "Notes",

        1000,

        required=operation == "reversal",
    )

    if operation == "reversal":

        reversal_of_id = positive_id(

            reversal_of_id,

            "Original transaction ID",
        )

    elif reversal_of_id is not None:

        raise ExpenseValidationError(
            "Only reversals can reference an original transaction."
        )

    try:

        reference = validate_transaction_reference(reference)

    except TreasuryError as exc:

        raise ExpenseValidationError(str(exc)) from exc

    lock_transaction_reference(reference)

    # Exact retries must return the original record.

    existing = IncomeExpenseTransaction.objects.filter(

        reference=reference,

    ).first()

    if existing is not None:

        if (

            existing.created_by_id != user.pk

            or existing.category_id != category_id

            or existing.currency_id != currency_id

            or existing.operation != operation

            or existing.amount != amount

            or existing.session_id != session_id

            or existing.external_reference != external_reference

            or existing.notes != notes

            or existing.reversal_of_id != reversal_of_id

        ):

            raise ExpenseConflictError(
                "Transaction reference already exists with different details."
            )

        return existing

    if (

        CashTransaction.objects.filter(
            reference=reference,
        ).exists()

        or JournalEntry.objects.filter(
            source_type="treasury",
            source_reference=str(reference),
        ).exists()

    ):

        raise ExpenseConflictError(
            "Transaction reference is already in use."
        )

    category = (

        IncomeExpenseCategory.objects

        .select_for_update()

        .filter(pk=category_id)

        .first()
    )

    if category is None:

        raise ExpenseNotFoundError(
            "Income or expense category does not exist."
        )

    if operation != "reversal":

        if not category.is_active:

            raise ExpenseValidationError(
                "Income or expense category is inactive."
            )

        if category.kind != operation:

            raise ExpenseValidationError(
                "Transaction operation must match the category kind."
            )

    currency = Currency.objects.filter(

        pk=currency_id,

        is_active=True,

    ).first()

    if currency is None:

        raise ExpenseNotFoundError(
            "Active currency does not exist."
        )

    try:

        amount = validate_cash_amount(
            amount,
            currency,
        )

    except TreasuryError as exc:

        raise ExpenseValidationError(str(exc)) from exc

    session = (

        CashSession.objects

        .select_for_update()

        .filter(pk=session_id)

        .first()
    )

    if session is None:

        raise ExpenseNotFoundError(
            "Cash session does not exist."
        )

    if (

        session.status != CashSession.Status.OPEN

        or session.business_date != timezone.localdate()

    ):

        raise ExpenseValidationError(
            "An open cash session for today is required."
        )

    cash_mapping = (

        CashRegisterAccount.objects

        .select_for_update()

        .filter(

            register_id=session.register_id,

            currency_id=currency.pk,

            is_active=True,
        )

        .first()
    )

    if cash_mapping is None:

        raise ExpenseValidationError(
            "The register has no active account for this currency."
        )

    if operation == "reversal":

        original = (

            IncomeExpenseTransaction.objects

            .select_for_update()

            .filter(pk=reversal_of_id)

            .first()
        )

        if original is None:

            raise ExpenseNotFoundError(
                "Original transaction does not exist."
            )

        if original.operation == "reversal":

            raise ExpenseValidationError(
                "A reversal cannot itself be reversed."
            )

        if (
            original.category_id != category.pk
            or original.currency_id != currency.pk
            or original.amount != amount
            or original.operation != category.kind
        ):

            raise ExpenseValidationError(
                "Reversal must match the complete original transaction."
            )

        if IncomeExpenseTransaction.objects.filter(
            reversal_of_id=original.pk,
        ).exists():

            raise ExpenseConflictError(
                "The original transaction has already been reversed."
            )

        if original.business_date > session.business_date:

            raise ExpenseValidationError(
                "A reversal cannot precede the original transaction."
            )

        cash_service = (
            cash_out
            if original.operation == "income"
            else cash_in
        )

    else:

        cash_service = (
            cash_in
            if operation == "income"
            else cash_out
        )

    counterpart = get_counterpart_account(
        category,
        currency,
    )

    # Treasury services enforce opening counts, closing
    # restrictions, available cash and journal integrity.

    try:

        movement = cash_service(

            user=user,

            session_id=session.pk,

            register_account_id=cash_mapping.pk,

            counterpart_account_id=counterpart.pk,

            amount=amount,

            description=f"Income expense {operation} [{reference}]",

            reference=reference,
        )

    except TreasuryError as exc:

        raise ExpenseValidationError(str(exc)) from exc

    return IncomeExpenseTransaction.objects.create(

        reference=reference,

        category=category,

        currency=currency,

        operation=operation,

        amount=amount,

        session=session,

        cash_transaction=movement,

        business_date=session.business_date,

        external_reference=external_reference,

        notes=notes,

        reversal_of_id=reversal_of_id,

        created_by=user,
    )


def record_transaction(
    *,
    user,
    reference,
    category_id,
    currency_id,
    operation,
    amount,
    session_id,
    external_reference="",
    notes="",
):

    if operation not in ("income", "expense"):

        raise ExpenseValidationError(
            "Only income and expense operations may be recorded directly."
        )

    return _record_transaction(

        user=user,

        reference=reference,

        category_id=category_id,

        currency_id=currency_id,

        operation=operation,

        amount=amount,

        session_id=session_id,

        external_reference=external_reference,

        notes=notes,
    )


@transaction.atomic
def reverse_transaction(
    *,
    user,
    transaction_id,
    reference,
    session_id,
    reason,
):

    user = lock_manager(user)

    transaction_id = positive_id(

        transaction_id,

        "Original transaction ID",
    )

    original = IncomeExpenseTransaction.objects.filter(

        pk=transaction_id,

    ).first()

    if original is None:

        raise ExpenseNotFoundError(
            "Original transaction does not exist."
        )

    if original.operation == "reversal":

        raise ExpenseValidationError(
            "A reversal cannot itself be reversed."
        )

    return _record_transaction(

        user=user,

        reference=reference,

        category_id=original.category_id,

        currency_id=original.currency_id,

        operation="reversal",

        amount=original.amount,

        session_id=session_id,

        external_reference="",

        notes=reason,

        reversal_of_id=original.pk,
    )
