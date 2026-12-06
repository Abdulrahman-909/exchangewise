from decimal import (
    Decimal,
    InvalidOperation,
    localcontext,
)

from apps.treasury.models import CashCount

from .exceptions import InvalidCashCountError
from .validators import validate_text


MAX_COUNT_AMOUNT = Decimal(
    "9" * 44 + "." + "9" * 6
)


def validate_count_type(count_type):

    if count_type not in (
        CashCount.CountType.OPENING,
        CashCount.CountType.CLOSING,
    ):

        raise InvalidCashCountError(
            "Invalid cash count type."
        )

    return count_type


def validate_count_amount(
    amount,
    currency,
    *,
    allow_negative=False,
):

    if currency is None or not currency.pk:

        raise InvalidCashCountError(
            "A valid currency is required."
        )

    if not currency.is_active:

        raise InvalidCashCountError(
            "The currency is inactive."
        )

    if isinstance(amount, bool) or not isinstance(
        amount,
        (Decimal, str, int),
    ):

        raise InvalidCashCountError(
            "Cash count amount must be a decimal, string or integer."
        )

    try:

        amount = Decimal(amount)

    except (InvalidOperation, ValueError) as exc:

        raise InvalidCashCountError(
            "Invalid cash count amount."
        ) from exc

    if not amount.is_finite():

        raise InvalidCashCountError(
            "Cash count amount must be finite."
        )

    if not allow_negative and amount < 0:

        raise InvalidCashCountError(
            "Counted cash cannot be negative."
        )

    if amount.copy_abs() > MAX_COUNT_AMOUNT:

        raise InvalidCashCountError(
            "Cash count amount exceeds the supported limit."
        )

    decimal_places = currency.decimal_places

    if (
        type(decimal_places) is not int
        or not 0 <= decimal_places <= 6
    ):

        raise InvalidCashCountError(
            "Invalid currency precision."
        )

    quantum = Decimal("1").scaleb(
        -decimal_places
    )

    try:

        with localcontext() as context:

            context.prec = 60

            normalized = amount.quantize(
                quantum
            )

    except InvalidOperation as exc:

        raise InvalidCashCountError(
            "Invalid cash count precision."
        ) from exc

    if normalized != amount:

        raise InvalidCashCountError(
            "Cash count amount exceeds currency precision."
        )

    return normalized


def validate_count_notes(notes):

    notes = validate_text(
        notes,
        field_name="Cash count notes",
        max_length=1000,
        required=False,
    )

    if "\x00" in notes:

        raise InvalidCashCountError(
            "Cash count notes contain invalid characters."
        )

    return notes



from datetime import timedelta

from django.db import IntegrityError, transaction
from django.db.models import Q
from django.utils import timezone

from apps.treasury.models import CashTransaction

from .balances import get_register_account_balance

from .exceptions import (
    DuplicateCashCountError,
)

from .validators import (
    validate_positive_id,
    validate_active_register_account,
    validate_open_session,
)

from .sessions import lock_operation_user

from .locking import (
    lock_cash_sessions,
    lock_register_accounts,
    lock_ledger_accounts,
)


def lock_count_context(
    *,
    user,
    session_id,
    register_account_id,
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

    sessions = lock_cash_sessions(
        session_ids=[session_id],
    )

    session = sessions[session_id]

    mappings = lock_register_accounts(
        register_account_ids=[register_account_id],
    )

    mapping = mappings[register_account_id]

    accounts = lock_ledger_accounts(
        account_ids=[mapping.account_id],
    )

    mapping.account = accounts[mapping.account_id]

    validate_active_register_account(mapping)

    validate_open_session(
        session,
        register_id=mapping.register_id,
        business_date=timezone.localdate(),
    )

    return user, session, mapping


def ensure_count_not_recorded(
    *,
    session,
    mapping,
    count_type,
):

    validate_count_type(count_type)

    if CashCount.objects.filter(
        session_id=session.pk,
        register_account_id=mapping.pk,
        count_type=count_type,
    ).exists():

        raise DuplicateCashCountError(
            "This cash count has already been recorded."
        )


def create_cash_count(
    *,
    user,
    session,
    mapping,
    count_type,
    expected_amount,
    counted_amount,
    notes,
):

    expected_amount = validate_count_amount(
        expected_amount,
        mapping.currency,
        allow_negative=True,
    )

    counted_amount = validate_count_amount(
        counted_amount,
        mapping.currency,
    )

    try:

        with transaction.atomic():

            count = CashCount.objects.create(
                session=session,
                register_account=mapping,
                count_type=count_type,
                expected_amount=expected_amount,
                counted_amount=counted_amount,
                counted_by=user,
                notes=notes,
            )

    except IntegrityError as exc:

        constraint_name = getattr(
            getattr(exc.__cause__, "diag", None),
            "constraint_name",
            None,
        )

        if constraint_name == "treasury_unique_cash_count":

            raise DuplicateCashCountError(
                "This cash count has already been recorded."
            ) from exc

        raise

    return count


@transaction.atomic
def record_opening_count(
    *,
    user,
    session_id,
    register_account_id,
    counted_amount,
    notes="",
):

    user, session, mapping = lock_count_context(
        user=user,
        session_id=session_id,
        register_account_id=register_account_id,
    )

    notes = validate_count_notes(notes)

    counted_amount = validate_count_amount(
        counted_amount,
        mapping.currency,
    )

    ensure_count_not_recorded(
        session=session,
        mapping=mapping,
        count_type=CashCount.CountType.OPENING,
    )

    if CashCount.objects.filter(
        session_id=session.pk,
        register_account_id=mapping.pk,
        count_type=CashCount.CountType.CLOSING,
    ).exists():

        raise InvalidCashCountError(
            "Opening count cannot follow a closing count."
        )

    has_movements = CashTransaction.objects.filter(
        Q(
            source_session_id=session.pk,
            source_account_id=mapping.pk,
        )
        |
        Q(
            destination_session_id=session.pk,
            destination_account_id=mapping.pk,
        )
    ).exists()

    if has_movements:

        raise InvalidCashCountError(
            "Opening count must be recorded "
            "before the first cash transaction."
        )

    opening_date = (
        session.business_date - timedelta(days=1)
    )

    balance = get_register_account_balance(
        user=user,
        register_account_id=mapping.pk,
        as_of=opening_date,
    )

    return create_cash_count(
        user=user,
        session=session,
        mapping=mapping,
        count_type=CashCount.CountType.OPENING,
        expected_amount=balance["balance"],
        counted_amount=counted_amount,
        notes=notes,
    )



from .balances import get_session_balance

from .exceptions import (
    MissingCashCountError,
    TreasuryAccountingError,
)


@transaction.atomic
def record_closing_count(
    *,
    user,
    session_id,
    register_account_id,
    counted_amount,
    notes="",
):

    user, session, mapping = lock_count_context(
        user=user,
        session_id=session_id,
        register_account_id=register_account_id,
    )

    notes = validate_count_notes(notes)

    counted_amount = validate_count_amount(
        counted_amount,
        mapping.currency,
    )

    ensure_count_not_recorded(
        session=session,
        mapping=mapping,
        count_type=CashCount.CountType.CLOSING,
    )

    opening_exists = CashCount.objects.filter(
        session_id=session.pk,
        register_account_id=mapping.pk,
        count_type=CashCount.CountType.OPENING,
    ).exists()

    if not opening_exists:

        raise MissingCashCountError(
            "An opening count is required "
            "before recording a closing count."
        )

    session_balance = get_session_balance(
        user=user,
        session_id=session.pk,
        register_account_id=mapping.pk,
    )

    ledger_balance = get_register_account_balance(
        user=user,
        register_account_id=mapping.pk,
        as_of=session.business_date,
    )

    expected_amount = session_balance[
        "expected_balance"
    ]

    if expected_amount != ledger_balance["balance"]:

        raise TreasuryAccountingError(
            "Session balance does not match "
            "the accounting ledger balance."
        )

    return create_cash_count(
        user=user,
        session=session,
        mapping=mapping,
        count_type=CashCount.CountType.CLOSING,
        expected_amount=expected_amount,
        counted_amount=counted_amount,
        notes=notes,
    )



from apps.treasury.models import CashSession

from .exceptions import CashSessionNotFoundError

from .validators import validate_view_user


def get_cash_counts_queryset():

    return (
        CashCount.objects
        .select_related(
            "session",
            "session__register",
            "register_account",
            "register_account__currency",
            "register_account__account",
            "counted_by",
        )
        .order_by(
            "-counted_at",
            "-pk",
        )
    )


def build_cash_count_result(*, count):

    difference = count.difference

    if difference < 0:

        difference_status = "shortage"

    elif difference > 0:

        difference_status = "surplus"

    else:

        difference_status = "balanced"

    return {
        "id": count.pk,

        "session_id": count.session_id,
        "session_status": count.session.status,
        "business_date": count.session.business_date,

        "register_id": count.session.register_id,
        "register_code": count.session.register.code,
        "register_name": count.session.register.name_en,

        "register_account_id": count.register_account_id,

        "account_id": count.register_account.account_id,
        "account_code": count.register_account.account.code,

        "currency_id": count.register_account.currency_id,
        "currency": count.register_account.currency.code,

        "count_type": count.count_type,

        "expected_amount": count.expected_amount,
        "counted_amount": count.counted_amount,
        "difference": difference,
        "difference_status": difference_status,

        "counted_by_id": count.counted_by_id,
        "counted_by": count.counted_by.username,
        "counted_at": count.counted_at,

        "notes": count.notes,
    }


def get_cash_count(
    *,
    user,
    count_id,
):

    validate_view_user(user)

    count_id = validate_positive_id(
        count_id,
        field_name="Cash count ID",
    )

    try:

        count = get_cash_counts_queryset().get(
            pk=count_id,
        )

    except CashCount.DoesNotExist as exc:

        raise MissingCashCountError(
            "Cash count does not exist."
        ) from exc

    return build_cash_count_result(
        count=count,
    )


def list_cash_counts(
    *,
    user,
    session_id=None,
    register_id=None,
    register_account_id=None,
    currency_id=None,
    count_type=None,
):

    validate_view_user(user)

    queryset = get_cash_counts_queryset()

    if session_id is not None:

        session_id = validate_positive_id(
            session_id,
            field_name="Session ID",
        )

        queryset = queryset.filter(
            session_id=session_id,
        )

    if register_id is not None:

        register_id = validate_positive_id(
            register_id,
            field_name="Register ID",
        )

        queryset = queryset.filter(
            session__register_id=register_id,
        )

    if register_account_id is not None:

        register_account_id = validate_positive_id(
            register_account_id,
            field_name="Register account ID",
        )

        queryset = queryset.filter(
            register_account_id=register_account_id,
        )

    if currency_id is not None:

        currency_id = validate_positive_id(
            currency_id,
            field_name="Currency ID",
        )

        queryset = queryset.filter(
            register_account__currency_id=currency_id,
        )

    if count_type is not None:

        count_type = validate_count_type(
            count_type,
        )

        queryset = queryset.filter(
            count_type=count_type,
        )

    return [
        build_cash_count_result(count=count)
        for count in queryset
    ]


def get_session_cash_counts(
    *,
    user,
    session_id,
):

    validate_view_user(user)

    session_id = validate_positive_id(
        session_id,
        field_name="Session ID",
    )

    if not CashSession.objects.filter(
        pk=session_id,
    ).exists():

        raise CashSessionNotFoundError(
            "Cash session does not exist."
        )

    return list_cash_counts(
        user=user,
        session_id=session_id,
    )



from django.db import connection

from apps.treasury.models import CashRegisterAccount

from .exceptions import InvalidCashSessionError


def validate_required_session_counts(
    *,
    user,
    session,
):

    if not connection.in_atomic_block:

        raise TreasuryAccountingError(
            "Session count validation requires "
            "an atomic transaction."
        )

    user = lock_operation_user(user)

    sessions = lock_cash_sessions(
        session_ids=[session.pk],
    )

    session = sessions[session.pk]

    validate_open_session(session)

    mapping_ids = list(
        CashRegisterAccount.objects.filter(
            register_id=session.register_id,
        )
        .order_by("pk")
        .values_list("pk", flat=True)
    )

    mappings = lock_register_accounts(
        register_account_ids=mapping_ids,
    )

    counted_mapping_ids = set(
        CashCount.objects.filter(
            session_id=session.pk,
        ).values_list(
            "register_account_id",
            flat=True,
        )
    )

    outgoing_mapping_ids = set(
        CashTransaction.objects.filter(
            source_session_id=session.pk,
        ).values_list(
            "source_account_id",
            flat=True,
        )
    )

    incoming_mapping_ids = set(
        CashTransaction.objects.filter(
            destination_session_id=session.pk,
        ).values_list(
            "destination_account_id",
            flat=True,
        )
    )

    historical_mapping_ids = (
        counted_mapping_ids
        | outgoing_mapping_ids
        | incoming_mapping_ids
    )

    required_mappings = [
        mapping
        for mapping in mappings.values()
        if (
            mapping.is_active
            or mapping.pk in historical_mapping_ids
        )
    ]

    for mapping in required_mappings:

        if not mapping.is_active:

            raise InvalidCashSessionError(
                "An inactive register account has activity "
                "in this session and requires reconciliation."
            )

    if not required_mappings:

        raise InvalidCashSessionError(
            "The cash session has no active register accounts."
        )

    accounts = lock_ledger_accounts(
        account_ids=[
            mapping.account_id
            for mapping in required_mappings
        ],
    )

    counts = {
        (count.register_account_id, count.count_type): count
        for count in CashCount.objects.filter(
            session_id=session.pk,
        )
    }

    results = []

    for mapping in required_mappings:

        mapping.account = accounts[mapping.account_id]

        validate_active_register_account(mapping)

        opening = counts.get(
            (mapping.pk, CashCount.CountType.OPENING)
        )

        closing = counts.get(
            (mapping.pk, CashCount.CountType.CLOSING)
        )

        if opening is None:

            raise MissingCashCountError(
                f"Opening count is required for "
                f"{mapping.currency.code}."
            )

        if closing is None:

            raise MissingCashCountError(
                f"Closing count is required for "
                f"{mapping.currency.code}."
            )

        if closing.counted_at < opening.counted_at:

            raise InvalidCashCountError(
                "Closing count cannot precede opening count."
            )

        session_balance = get_session_balance(
            user=user,
            session_id=session.pk,
            register_account_id=mapping.pk,
        )

        ledger_balance = get_register_account_balance(
            user=user,
            register_account_id=mapping.pk,
            as_of=session.business_date,
        )

        if opening.expected_amount != session_balance["opening_balance"]:

            raise TreasuryAccountingError(
                f"Opening balance has changed for "
                f"{mapping.currency.code}."
            )

        if session_balance["expected_balance"] != ledger_balance["balance"]:

            raise TreasuryAccountingError(
                f"Session and ledger balances do not match for "
                f"{mapping.currency.code}."
            )

        if closing.expected_amount != ledger_balance["balance"]:

            raise TreasuryAccountingError(
                f"Closing balance has changed for "
                f"{mapping.currency.code}."
            )

        results.append({
            "register_account_id": mapping.pk,
            "currency_id": mapping.currency_id,
            "currency": mapping.currency.code,

            "opening_count_id": opening.pk,
            "opening_expected": opening.expected_amount,
            "opening_counted": opening.counted_amount,
            "opening_difference": opening.difference,

            "closing_count_id": closing.pk,
            "closing_expected": closing.expected_amount,
            "closing_counted": closing.counted_amount,
            "closing_difference": closing.difference,

            "has_discrepancy": (
                opening.difference != 0
                or closing.difference != 0
            ),
        })

    return results
