from uuid import UUID

from apps.treasury.models import CashRegisterAccount

from .exceptions import (
    InvalidCashTransactionError,
)

from .validators import validate_text


def validate_transaction_reference(reference):

    if isinstance(reference, UUID):

        result = reference

    elif isinstance(reference, str):

        try:

            result = UUID(reference)

        except ValueError as exc:

            raise InvalidCashTransactionError(
                "A valid transaction UUID is required."
            ) from exc

    else:

        raise InvalidCashTransactionError(
            "A valid transaction UUID is required."
        )

    if result.int == 0:

        raise InvalidCashTransactionError(
            "An empty transaction UUID is not allowed."
        )

    return result


def validate_transaction_description(description):

    description = validate_text(
        description,
        field_name="Transaction description",
        max_length=1000,
    )

    if "\x00" in description:

        raise InvalidCashTransactionError(
            "Transaction description contains invalid characters."
        )

    return description


def validate_counterpart_account(
    *,
    account,
    currency_id,
):

    if account is None or account.pk is None:

        raise InvalidCashTransactionError(
            "A valid counterpart account is required."
        )

    if not account.is_active:

        raise InvalidCashTransactionError(
            "The counterpart account is inactive."
        )

    if not account.is_postable:

        raise InvalidCashTransactionError(
            "The counterpart account must be postable."
        )

    if account.currency_id != currency_id:

        raise InvalidCashTransactionError(
            "Counterpart account currency mismatch."
        )

    if CashRegisterAccount.objects.filter(
        account_id=account.pk,
    ).exists():

        raise InvalidCashTransactionError(
            "Managed cash accounts require a cash transfer."
        )

    return account



from django.db import transaction
from django.utils import timezone

from apps.accounting.models import Account

from apps.treasury.models import (
    CashSession,
    CashTransaction,
)

from .accounting import _post_treasury_journal

from .idempotency import (
    lock_transaction_reference,
    find_existing_transaction,
    resolve_existing_cash_in,
    resolve_existing_cash_out,
    resolve_existing_cash_transfer,
)

from .sessions import lock_operation_user

from .exceptions import (
    CashSessionNotFoundError,
    RegisterAccountNotFoundError,
    DuplicateCashTransactionError,
    TreasuryPermissionError,
)

from .validators import (
    validate_positive_id,
    validate_active_register_account,
    validate_open_session,
    validate_cash_amount,
)




from apps.treasury.models import CashCount


def ensure_opening_count(*, session, mapping):

    if not connection.in_atomic_block:

        raise TreasuryAccountingError(
            "Opening count protection requires an atomic transaction."
        )

    if not CashCount.objects.filter(
        session_id=session.pk,
        register_account_id=mapping.pk,
        count_type=CashCount.CountType.OPENING,
    ).exists():

        raise InvalidCashTransactionError(
            "An opening count is required before recording cash transactions."
        )


def ensure_no_closing_count(*, session, mapping):

    if not connection.in_atomic_block:

        raise TreasuryAccountingError(
            "Closing count protection requires an atomic transaction."
        )

    if CashCount.objects.filter(
        session_id=session.pk,
        register_account_id=mapping.pk,
        count_type=CashCount.CountType.CLOSING,
    ).exists():

        raise InvalidCashTransactionError(
            "Cash transactions are not allowed "
            "after a closing count."
        )


@transaction.atomic
def cash_in(
    *,
    user,
    session_id,
    register_account_id,
    counterpart_account_id,
    amount,
    description,
    reference,
):

    user = lock_operation_user(user)

    session_id = validate_positive_id(
        session_id,
        field_name="Session ID",
    )

    register_account_id = validate_positive_id(
        register_account_id,
        field_name="Register account ID",
    )

    counterpart_account_id = validate_positive_id(
        counterpart_account_id,
        field_name="Counterpart account ID",
    )

    reference = validate_transaction_reference(reference)

    description = validate_transaction_description(
        description,
    )

    if user.role == "cashier":

        raise TreasuryPermissionError(
            "Cash in requires an approved counterpart policy."
        )

    lock_transaction_reference(reference)

    existing = find_existing_transaction(reference)

    if existing is not None:

        return resolve_existing_cash_in(
            movement=existing,
            user=user,
            session_id=session_id,
            register_account_id=register_account_id,
            counterpart_account_id=counterpart_account_id,
            amount=amount,
            description=description,
        )

    try:

        session = (
            CashSession.objects
            .select_for_update()
            .get(pk=session_id)
        )

    except CashSession.DoesNotExist as exc:

        raise CashSessionNotFoundError(
            "Cash session does not exist."
        ) from exc

    try:

        mapping = (
            CashRegisterAccount.objects
            .select_for_update()
            .get(pk=register_account_id)
        )

    except CashRegisterAccount.DoesNotExist as exc:

        raise RegisterAccountNotFoundError(
            "Register account does not exist."
        ) from exc

    validate_active_register_account(mapping)

    validate_open_session(
        session,
        register_id=mapping.register_id,
        business_date=timezone.localdate(),
    )


    ensure_opening_count(
        session=session,
        mapping=mapping,
    )

    ensure_no_closing_count(
        session=session,
        mapping=mapping,
    )

    amount = validate_cash_amount(
        amount,
        mapping.currency,
    )

    account_ids = {
        mapping.account_id,
        counterpart_account_id,
    }

    accounts = {
        account.pk: account
        for account in (
            Account.objects
            .select_for_update()
            .filter(pk__in=account_ids)
            .order_by("pk")
        )
    }

    counterpart = accounts.get(
        counterpart_account_id,
    )

    validate_counterpart_account(
        account=counterpart,
        currency_id=mapping.currency_id,
    )

    journal = _post_treasury_journal(
        user=user,
        description=description,
        entry_date=session.business_date,
        source_reference=str(reference),
        lines=[
            {
                "account_id": mapping.account_id,
                "debit": amount,
            },
            {
                "account_id": counterpart.pk,
                "credit": amount,
            },
        ],
    )

    movement = CashTransaction.objects.create(
        reference=reference,
        transaction_type=CashTransaction.TransactionType.CASH_IN,
        destination_account=mapping,
        destination_session=session,
        currency_id=mapping.currency_id,
        amount=amount,
        transaction_date=session.business_date,
        description=description,
        journal_entry=journal,
        created_by=user,
    )

    return movement



from django.db import connection

from apps.accounting.services.balances import (
    get_account_balance,
)

from apps.accounting.services.exceptions import (
    AccountingError,
)

from .exceptions import (
    InsufficientCashBalanceError,
    TreasuryAccountingError,
)


def ensure_sufficient_cash_balance(
    *,
    mapping,
    amount,
):

    if not connection.in_atomic_block:

        raise TreasuryAccountingError(
            "Balance protection requires an atomic transaction."
        )

    try:

        locked_account = (
            Account.objects
            .select_for_update()
            .get(pk=mapping.account_id)
        )

    except Account.DoesNotExist as exc:

        raise TreasuryAccountingError(
            "Cash register ledger account does not exist."
        ) from exc

    mapping.account = locked_account

    validate_active_register_account(mapping)

    amount = validate_cash_amount(
        amount,
        mapping.currency,
    )

    try:

        available_balance = get_account_balance(
            account_id=locked_account.pk,
        )

    except AccountingError as exc:

        raise TreasuryAccountingError(
            str(exc)
        ) from exc

    if available_balance < amount:

        raise InsufficientCashBalanceError(
            "The cash register has insufficient available balance."
        )

    return available_balance



@transaction.atomic
def cash_out(
    *,
    user,
    session_id,
    register_account_id,
    counterpart_account_id,
    amount,
    description,
    reference,
):

    user = lock_operation_user(user)

    if user.role == "cashier":

        raise TreasuryPermissionError(
            "Cash out requires an approved counterpart policy."
        )

    session_id = validate_positive_id(
        session_id,
        field_name="Session ID",
    )

    register_account_id = validate_positive_id(
        register_account_id,
        field_name="Register account ID",
    )

    counterpart_account_id = validate_positive_id(
        counterpart_account_id,
        field_name="Counterpart account ID",
    )

    reference = validate_transaction_reference(reference)

    description = validate_transaction_description(
        description,
    )

    lock_transaction_reference(reference)

    existing = find_existing_transaction(reference)

    if existing is not None:

        return resolve_existing_cash_out(
            movement=existing,
            user=user,
            session_id=session_id,
            register_account_id=register_account_id,
            counterpart_account_id=counterpart_account_id,
            amount=amount,
            description=description,
        )

    try:

        session = (
            CashSession.objects
            .select_for_update()
            .get(pk=session_id)
        )

    except CashSession.DoesNotExist as exc:

        raise CashSessionNotFoundError(
            "Cash session does not exist."
        ) from exc

    try:

        mapping = (
            CashRegisterAccount.objects
            .select_for_update()
            .get(pk=register_account_id)
        )

    except CashRegisterAccount.DoesNotExist as exc:

        raise RegisterAccountNotFoundError(
            "Register account does not exist."
        ) from exc

    validate_active_register_account(mapping)

    validate_open_session(
        session,
        register_id=mapping.register_id,
        business_date=timezone.localdate(),
    )


    ensure_opening_count(
        session=session,
        mapping=mapping,
    )

    ensure_no_closing_count(
        session=session,
        mapping=mapping,
    )

    amount = validate_cash_amount(
        amount,
        mapping.currency,
    )

    account_ids = {
        mapping.account_id,
        counterpart_account_id,
    }

    accounts = {
        account.pk: account
        for account in (
            Account.objects
            .select_for_update()
            .filter(pk__in=account_ids)
            .order_by("pk")
        )
    }

    counterpart = accounts.get(
        counterpart_account_id,
    )

    validate_counterpart_account(
        account=counterpart,
        currency_id=mapping.currency_id,
    )

    ensure_sufficient_cash_balance(
        mapping=mapping,
        amount=amount,
    )

    journal = _post_treasury_journal(
        user=user,
        description=description,
        entry_date=session.business_date,
        source_reference=str(reference),
        lines=[
            {
                "account_id": counterpart.pk,
                "debit": amount,
            },
            {
                "account_id": mapping.account_id,
                "credit": amount,
            },
        ],
    )

    movement = CashTransaction.objects.create(
        reference=reference,
        transaction_type=CashTransaction.TransactionType.CASH_OUT,
        source_account=mapping,
        source_session=session,
        currency_id=mapping.currency_id,
        amount=amount,
        transaction_date=session.business_date,
        description=description,
        journal_entry=journal,
        created_by=user,
    )

    return movement



def validate_transfer_accounts(
    *,
    source_mapping,
    destination_mapping,
):

    validate_active_register_account(
        source_mapping,
    )

    validate_active_register_account(
        destination_mapping,
    )

    if source_mapping.pk == destination_mapping.pk:

        raise InvalidCashTransactionError(
            "Source and destination accounts must be different."
        )

    if source_mapping.register_id == destination_mapping.register_id:

        raise InvalidCashTransactionError(
            "Source and destination registers must be different."
        )

    if source_mapping.account_id == destination_mapping.account_id:

        raise InvalidCashTransactionError(
            "Source and destination ledger accounts must be different."
        )

    if source_mapping.currency_id != destination_mapping.currency_id:

        raise InvalidCashTransactionError(
            "Cash transfer requires matching currencies."
        )

    return source_mapping, destination_mapping


def validate_transfer_sessions(
    *,
    source_session,
    destination_session,
    source_mapping,
    destination_mapping,
):

    if source_session.pk == destination_session.pk:

        raise InvalidCashTransactionError(
            "Source and destination sessions must be different."
        )

    business_date = timezone.localdate()

    validate_open_session(
        source_session,
        register_id=source_mapping.register_id,
        business_date=business_date,
    )

    validate_open_session(
        destination_session,
        register_id=destination_mapping.register_id,
        business_date=business_date,
    )

    if source_session.business_date != destination_session.business_date:

        raise InvalidCashTransactionError(
            "Transfer sessions must have matching business dates."
        )

    return business_date



from .locking import (
    lock_cash_sessions,
    lock_register_accounts,
    lock_ledger_accounts,
)


@transaction.atomic
def cash_transfer(
    *,
    user,
    source_session_id,
    destination_session_id,
    source_register_account_id,
    destination_register_account_id,
    amount,
    description,
    reference,
):

    user = lock_operation_user(user)

    if user.role not in ("owner", "manager"):

        raise TreasuryPermissionError(
            "Cash transfer requires management permission."
        )

    source_session_id = validate_positive_id(
        source_session_id,
        field_name="Source session ID",
    )

    destination_session_id = validate_positive_id(
        destination_session_id,
        field_name="Destination session ID",
    )

    source_register_account_id = validate_positive_id(
        source_register_account_id,
        field_name="Source register account ID",
    )

    destination_register_account_id = validate_positive_id(
        destination_register_account_id,
        field_name="Destination register account ID",
    )

    reference = validate_transaction_reference(reference)

    description = validate_transaction_description(
        description,
    )

    lock_transaction_reference(reference)

    existing = find_existing_transaction(reference)

    if existing is not None:

        return resolve_existing_cash_transfer(
            movement=existing,
            user=user,
            source_session_id=source_session_id,
            destination_session_id=destination_session_id,
            source_register_account_id=source_register_account_id,
            destination_register_account_id=destination_register_account_id,
            amount=amount,
            description=description,
        )

    sessions = lock_cash_sessions(
        session_ids=[
            source_session_id,
            destination_session_id,
        ],
    )

    source_session = sessions[source_session_id]

    destination_session = sessions[destination_session_id]

    mappings = lock_register_accounts(
        register_account_ids=[
            source_register_account_id,
            destination_register_account_id,
        ],
    )

    source_mapping = mappings[source_register_account_id]

    destination_mapping = mappings[
        destination_register_account_id
    ]

    accounts = lock_ledger_accounts(
        account_ids=[
            source_mapping.account_id,
            destination_mapping.account_id,
        ],
    )

    source_mapping.account = accounts[
        source_mapping.account_id
    ]

    destination_mapping.account = accounts[
        destination_mapping.account_id
    ]

    validate_transfer_accounts(
        source_mapping=source_mapping,
        destination_mapping=destination_mapping,
    )

    business_date = validate_transfer_sessions(
        source_session=source_session,
        destination_session=destination_session,
        source_mapping=source_mapping,
        destination_mapping=destination_mapping,
    )


    ensure_opening_count(
        session=source_session,
        mapping=source_mapping,
    )

    ensure_no_closing_count(
        session=source_session,
        mapping=source_mapping,
    )

    ensure_opening_count(
        session=destination_session,
        mapping=destination_mapping,
    )

    ensure_no_closing_count(
        session=destination_session,
        mapping=destination_mapping,
    )

    amount = validate_cash_amount(
        amount,
        source_mapping.currency,
    )

    ensure_sufficient_cash_balance(
        mapping=source_mapping,
        amount=amount,
    )

    journal = _post_treasury_journal(
        user=user,
        description=description,
        entry_date=business_date,
        source_reference=str(reference),
        lines=[
            {
                "account_id": destination_mapping.account_id,
                "debit": amount,
            },
            {
                "account_id": source_mapping.account_id,
                "credit": amount,
            },
        ],
    )

    movement = CashTransaction.objects.create(
        reference=reference,
        transaction_type=CashTransaction.TransactionType.TRANSFER,
        source_account=source_mapping,
        destination_account=destination_mapping,
        source_session=source_session,
        destination_session=destination_session,
        currency_id=source_mapping.currency_id,
        amount=amount,
        transaction_date=business_date,
        description=description,
        journal_entry=journal,
        created_by=user,
    )

    return movement

# Transaction history

from django.db.models import Q

from .exceptions import CashTransactionNotFoundError

from .validators import (
    validate_view_user,
    validate_business_date,
)


def get_cash_transactions_queryset():

    return (
        CashTransaction.objects
        .select_related(
            "source_account__register",
            "destination_account__register",
            "source_session",
            "destination_session",
            "currency",
            "journal_entry",
            "created_by",
        )
        .order_by(
            "-transaction_date",
            "-pk",
        )
    )


def get_cash_transaction(
    *,
    user,
    transaction_id,
):

    validate_view_user(user)

    transaction_id = validate_positive_id(
        transaction_id,
        field_name="Transaction ID",
    )

    try:

        return get_cash_transactions_queryset().get(
            pk=transaction_id,
        )

    except CashTransaction.DoesNotExist as exc:

        raise CashTransactionNotFoundError(
            "Cash transaction does not exist."
        ) from exc


def list_cash_transactions(
    *,
    user,
    register_id=None,
    session_id=None,
    currency_id=None,
    transaction_type=None,
    date_from=None,
    date_to=None,
):

    validate_view_user(user)

    queryset = get_cash_transactions_queryset()

    if register_id is not None:

        register_id = validate_positive_id(
            register_id,
            field_name="Register ID",
        )

        queryset = queryset.filter(
            Q(source_account__register_id=register_id)
            |
            Q(destination_account__register_id=register_id)
        )

    if session_id is not None:

        session_id = validate_positive_id(
            session_id,
            field_name="Session ID",
        )

        queryset = queryset.filter(
            Q(source_session_id=session_id)
            |
            Q(destination_session_id=session_id)
        )

    if currency_id is not None:

        currency_id = validate_positive_id(
            currency_id,
            field_name="Currency ID",
        )

        queryset = queryset.filter(
            currency_id=currency_id,
        )

    if transaction_type is not None:

        if transaction_type not in (
            "cash_in",
            "cash_out",
            "transfer",
        ):

            raise InvalidCashTransactionError(
                "Invalid cash transaction type."
            )

        queryset = queryset.filter(
            transaction_type=transaction_type,
        )

    if date_from is not None:

        date_from = validate_business_date(date_from)

        queryset = queryset.filter(
            transaction_date__gte=date_from,
        )

    if date_to is not None:

        date_to = validate_business_date(date_to)

        queryset = queryset.filter(
            transaction_date__lte=date_to,
        )

    if (
        date_from is not None
        and date_to is not None
        and date_from > date_to
    ):

        raise InvalidCashTransactionError(
            "Start date cannot be after end date."
        )

    return queryset
