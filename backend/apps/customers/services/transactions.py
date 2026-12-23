from decimal import Decimal, InvalidOperation, localcontext

from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from apps.accounting.models import JournalEntry
from apps.accounting.services.balances import get_account_balance

from apps.customers.models import (
    Customer,
    CustomerAccount,
    CustomerTransaction,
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

from .management import (
    validate_management_user,
    validate_text,
)

from .exceptions import (
    CustomerValidationError,
    CustomerConflictError,
    CustomerNotFoundError,
)


ZERO = Decimal("0")


def positive_id(value, field):

    if type(value) is not int or value <= 0:
        raise CustomerValidationError(
            f"{field} must be a positive integer."
        )

    return value


def decimal_amount(value):

    if isinstance(value, (bool, float)):
        raise CustomerValidationError(
            "Floating-point and boolean amounts are not allowed."
        )

    if not isinstance(value, (str, int, Decimal)):
        raise CustomerValidationError(
            "Invalid monetary amount type."
        )

    try:

        amount = Decimal(value)

    except (InvalidOperation, ValueError, TypeError) as exc:

        raise CustomerValidationError(
            "Invalid monetary amount."
        ) from exc

    if not amount.is_finite() or amount <= ZERO:

        raise CustomerValidationError(
            "Amount must be finite and greater than zero."
        )

    return amount


def get_outstanding_loan(loan):

    if loan.operation != CustomerTransaction.Operation.LOAN:

        raise CustomerValidationError(
            "The selected transaction is not a loan."
        )

    if CustomerTransaction.objects.filter(
        reversal_of_id=loan.pk,
    ).exists():

        return ZERO

    repaid = loan.repayments.filter(
        operation=CustomerTransaction.Operation.REPAYMENT,
        reversal__isnull=True,
    ).aggregate(
        total=Sum("amount"),
    )["total"] or ZERO

    with localcontext() as context:

        context.prec = 50

        return loan.amount - repaid


@transaction.atomic
def record_customer_transaction(
    *,
    user,
    reference,
    customer_account_id,
    operation,
    amount,
    session_id,
    loan_id=None,
    reversal_of_id=None,
    notes="",
):

    user = validate_management_user(user)

    customer_account_id = positive_id(
        customer_account_id,
        "Customer account ID",
    )

    session_id = positive_id(
        session_id,
        "Cash session ID",
    )

    if operation not in CustomerTransaction.Operation.values:

        raise CustomerValidationError(
            "Invalid customer operation."
        )

    amount = decimal_amount(amount)

    notes = validate_text(
        notes,
        "Notes",
        1000,
        required=operation == CustomerTransaction.Operation.REVERSAL,
    )

    if operation == CustomerTransaction.Operation.REVERSAL:

        reversal_of_id = positive_id(
            reversal_of_id,
            "Original transaction ID",
        )

    elif reversal_of_id is not None:

        raise CustomerValidationError(
            "Only reversals can reference an original transaction."
        )

    if operation == CustomerTransaction.Operation.REPAYMENT:

        loan_id = positive_id(
            loan_id,
            "Loan ID",
        )

    elif loan_id is not None:

        raise CustomerValidationError(
            "Only loan repayments can reference an original loan."
        )

    try:

        reference = validate_transaction_reference(reference)

    except TreasuryError as exc:

        raise CustomerValidationError(str(exc)) from exc

    lock_transaction_reference(reference)

    # Exact retries return the original transaction.

    existing = CustomerTransaction.objects.filter(
        reference=reference,
    ).first()

    if existing is not None:

        if (
            existing.created_by_id != user.pk
            or existing.customer_account_id != customer_account_id
            or existing.operation != operation
            or existing.amount != amount
            or existing.session_id != session_id
            or existing.loan_id != loan_id
            or existing.reversal_of_id != reversal_of_id
            or existing.notes != notes
        ):

            raise CustomerConflictError(
                "Reference already exists with different details."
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

        raise CustomerConflictError(
            "Transaction reference is already in use."
        )

    # Lock the customer before locking its currency account.

    customer_id = CustomerAccount.objects.filter(
        pk=customer_account_id,
    ).values_list(
        "customer_id",
        flat=True,
    ).first()

    if customer_id is None:

        raise CustomerNotFoundError(
            "Customer currency account does not exist."
        )

    customer = Customer.objects.select_for_update().get(
        pk=customer_id,
    )

    mapping = CustomerAccount.objects.select_for_update().get(
        pk=customer_account_id,
    )

    if not customer.is_active or not mapping.is_active:

        raise CustomerValidationError(
            "Customer and currency account must be active."
        )

    try:

        amount = validate_cash_amount(
            amount,
            mapping.currency,
        )

    except TreasuryError as exc:

        raise CustomerValidationError(str(exc)) from exc

    session = CashSession.objects.select_for_update().filter(
        pk=session_id,
    ).first()

    if session is None:

        raise CustomerNotFoundError(
            "Cash session does not exist."
        )

    if (
        session.status != CashSession.Status.OPEN
        or session.business_date != timezone.localdate()
    ):

        raise CustomerValidationError(
            "An open cash session for today is required."
        )

    cash_mapping = (
        CashRegisterAccount.objects.select_for_update()
        .filter(
            register_id=session.register_id,
            currency_id=mapping.currency_id,
            is_active=True,
        )
        .first()
    )

    if cash_mapping is None:

        raise CustomerValidationError(
            "The register has no active account for this currency."
        )

    # Determine the financial effect of a reversal.

    effective_operation = operation

    if operation == CustomerTransaction.Operation.REVERSAL:

        original = (
            CustomerTransaction.objects.select_for_update()
            .filter(
                pk=reversal_of_id,
                customer_account_id=mapping.pk,
            )
            .first()
        )

        if original is None:

            raise CustomerNotFoundError(
                "Original customer transaction does not exist."
            )

        if original.operation == CustomerTransaction.Operation.REVERSAL:

            raise CustomerValidationError(
                "A reversal cannot itself be reversed."
            )

        if CustomerTransaction.objects.filter(
            reversal_of_id=original.pk,
        ).exists():

            raise CustomerConflictError(
                "Customer transaction has already been reversed."
            )

        if original.amount != amount:

            raise CustomerValidationError(
                "Reversal must use the full original amount."
            )

        if original.business_date > session.business_date:

            raise CustomerValidationError(
                "Reversal cannot precede the original transaction."
            )

        if original.operation == CustomerTransaction.Operation.LOAN:

            if original.repayments.filter(
                operation=CustomerTransaction.Operation.REPAYMENT,
                reversal__isnull=True,
            ).exists():

                raise CustomerValidationError(
                    "Reverse existing loan repayments before reversing loan issuance."
                )

        effective_operation = {
            CustomerTransaction.Operation.DEPOSIT:
                CustomerTransaction.Operation.WITHDRAWAL,

            CustomerTransaction.Operation.WITHDRAWAL:
                CustomerTransaction.Operation.DEPOSIT,

            CustomerTransaction.Operation.LOAN:
                CustomerTransaction.Operation.REPAYMENT,

            CustomerTransaction.Operation.REPAYMENT:
                CustomerTransaction.Operation.LOAN,
        }[original.operation]

    # Validate the specific financial operation.

    if effective_operation == CustomerTransaction.Operation.DEPOSIT:

        counterpart_id = mapping.payable_account_id
        cash_service = cash_in

    elif effective_operation == CustomerTransaction.Operation.WITHDRAWAL:

        available = get_account_balance(
            account_id=mapping.payable_account_id,
        )

        if available < amount:

            raise CustomerValidationError(
                "Insufficient customer deposit balance."
            )

        counterpart_id = mapping.payable_account_id
        cash_service = cash_out

    elif effective_operation == CustomerTransaction.Operation.LOAN:

        counterpart_id = mapping.receivable_account_id
        cash_service = cash_out

    elif operation == CustomerTransaction.Operation.REVERSAL:

        counterpart_id = mapping.receivable_account_id
        cash_service = cash_in

    else:

        loan = (
            CustomerTransaction.objects.select_for_update()
            .filter(
                pk=loan_id,
                customer_account_id=mapping.pk,
                operation=CustomerTransaction.Operation.LOAN,
            )
            .first()
        )

        if loan is None:

            raise CustomerValidationError(
                "The original loan does not belong to this customer account."
            )

        if loan.business_date > session.business_date:

            raise CustomerValidationError(
                "Repayment cannot precede loan issuance."
            )

        outstanding = get_outstanding_loan(loan)

        if amount > outstanding:

            raise CustomerValidationError(
                "Repayment exceeds outstanding loan balance."
            )

        counterpart_id = mapping.receivable_account_id
        cash_service = cash_in

    # Existing treasury services enforce session counts,
    # register balances, accounting precision and journal integrity.

    try:

        movement = cash_service(
            user=user,
            session_id=session.pk,
            register_account_id=cash_mapping.pk,
            counterpart_account_id=counterpart_id,
            amount=amount,
            description=f"Customer {operation} [{reference}]",
            reference=reference,
        )

    except TreasuryError as exc:

        raise CustomerValidationError(str(exc)) from exc

    return CustomerTransaction.objects.create(
        reference=reference,
        customer_account=mapping,
        operation=operation,
        amount=amount,
        loan_id=loan_id,
        reversal_of_id=reversal_of_id,
        session=session,
        cash_transaction=movement,
        business_date=session.business_date,
        notes=notes,
        created_by=user,
    )


@transaction.atomic
def reverse_customer_transaction(
    *,
    user,
    reference,
    transaction_id,
    session_id,
    reason,
):

    user = validate_management_user(user)

    transaction_id = positive_id(
        transaction_id,
        "Transaction ID",
    )

    original = CustomerTransaction.objects.filter(
        pk=transaction_id,
    ).first()

    if original is None:

        raise CustomerNotFoundError(
            "Original customer transaction does not exist."
        )

    return record_customer_transaction(
        user=user,
        reference=reference,
        customer_account_id=original.customer_account_id,
        operation=CustomerTransaction.Operation.REVERSAL,
        amount=original.amount,
        session_id=session_id,
        reversal_of_id=original.pk,
        notes=reason,
    )
