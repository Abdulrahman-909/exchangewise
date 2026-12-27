from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction

from ..models import (
    CashRegister,
    CashRegisterAccount,
    CashSession,
)

from .exceptions import (
    TreasuryPermissionError,
    TreasuryValidationError,
    CashRegisterNotFoundError,
    CashSessionNotFoundError,
    SessionAlreadyOpenError,
    DuplicateDailySessionError,
)

from .validators import (
    validate_operation_user,
    validate_view_user,
    validate_positive_id,
    validate_business_date,
    validate_active_register,
    validate_text,
)


User = get_user_model()


def lock_operation_user(user):

    validate_operation_user(user)

    try:

        locked_user = (
            User.objects
            .select_for_update()
            .get(pk=user.pk)
        )

    except User.DoesNotExist as exc:

        raise TreasuryPermissionError(
            "The user does not exist."
        ) from exc

    return validate_operation_user(
        locked_user
    )


@transaction.atomic
def open_cash_session(
    *,
    user,
    register_id,
    business_date=None,
    notes="",
):

    user = lock_operation_user(user)

    register_id = validate_positive_id(
        register_id,
        field_name="Register ID",
    )

    business_date = validate_business_date(
        business_date
    )

    if business_date != timezone.localdate():

        raise TreasuryValidationError(
            "Cash sessions can only be opened "
            "for the current business date."
        )

    notes = validate_text(
        notes,
        field_name="Notes",
        max_length=1000,
        required=False,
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

    if not CashRegisterAccount.objects.filter(
        register_id=register.pk,
        is_active=True,
        account__is_active=True,
        account__is_postable=True,
        account__account_type="asset",
        currency__is_active=True,
    ).exists():

        raise TreasuryValidationError(
            "The cash register requires at least "
            "one active currency account."
        )

    if CashSession.objects.filter(
        register_id=register.pk,
        status="open",
        business_date__lt=business_date,
    ).exists():

        raise SessionAlreadyOpenError(
            "A previous business date session is still open. "
            "Management recovery is required."
        )

    if CashSession.objects.filter(
        register_id=register.pk,
        status="open",
    ).exists():

        raise SessionAlreadyOpenError(
            "This cash register already has "
            "an open session."
        )

    if CashSession.objects.filter(
        register_id=register.pk,
        business_date=business_date,
    ).exists():

        raise DuplicateDailySessionError(
            "A cash session already exists "
            "for this business date."
        )

    try:

        with transaction.atomic():

            session = CashSession.objects.create(
                register=register,
                business_date=business_date,
                status="open",
                opened_by=user,
                notes=notes,
            )

    except IntegrityError as exc:

        constraint_name = getattr(
            getattr(exc.__cause__, "diag", None),
            "constraint_name",
            None,
        )

        if constraint_name == "treasury_one_open_session":

            raise SessionAlreadyOpenError(
                "This cash register already has "
                "an open session."
            ) from exc

        if constraint_name == "treasury_unique_daily_session":

            raise DuplicateDailySessionError(
                "A cash session already exists "
                "for this business date."
            ) from exc

        raise

    return session


def get_cash_session(
    *,
    user,
    session_id,
):

    validate_view_user(user)

    session_id = validate_positive_id(
        session_id,
        field_name="Session ID",
    )

    try:

        return (
            CashSession.objects
            .select_related(
                "register",
                "opened_by",
                "closed_by",
            )
            .get(pk=session_id)
        )

    except CashSession.DoesNotExist as exc:

        raise CashSessionNotFoundError(
            "Cash session does not exist."
        ) from exc


def get_open_cash_session(
    *,
    user,
    register_id,
):

    validate_view_user(user)

    register_id = validate_positive_id(
        register_id,
        field_name="Register ID",
    )

    try:

        return (
            CashSession.objects
            .select_related(
                "register",
                "opened_by",
                "closed_by",
            )
            .get(
                register_id=register_id,
                status="open",
            )
        )

    except CashSession.DoesNotExist as exc:

        raise CashSessionNotFoundError(
            "No open cash session exists "
            "for this register."
        ) from exc


def list_cash_sessions(
    *,
    user,
    register_id=None,
    status=None,
    business_date=None,
):

    validate_view_user(user)

    queryset = (
        CashSession.objects
        .select_related(
            "register",
            "opened_by",
            "closed_by",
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

    if status is not None:

        if status not in ("open", "closed"):

            raise TreasuryValidationError(
                "Invalid cash session status."
            )

        queryset = queryset.filter(
            status=status,
        )

    if business_date is not None:

        business_date = validate_business_date(
            business_date
        )

        queryset = queryset.filter(
            business_date=business_date,
        )

    return list(
        queryset.order_by(
            "-business_date",
            "-pk",
        )
    )



def validate_session_closing_approval(
    *,
    user,
    count_results,
    discrepancy_reason="",
):

    validate_operation_user(user)

    discrepancy_reason = validate_text(
        discrepancy_reason,
        field_name="Discrepancy reason",
        max_length=1000,
        required=False,
    )

    if "\x00" in discrepancy_reason:

        raise TreasuryValidationError(
            "Discrepancy reason contains invalid characters."
        )

    has_discrepancy = any(
        result["opening_difference"] != 0
        or result["closing_difference"] != 0
        for result in count_results
    )

    if not has_discrepancy:

        if discrepancy_reason:

            raise TreasuryValidationError(
                "Discrepancy reason is not required "
                "for a balanced session."
            )

        return {
            "has_discrepancy": False,
            "approved_by_id": None,
            "discrepancy_reason": "",
        }

    if user.role not in ("owner", "manager"):

        raise TreasuryPermissionError(
            "Closing a session with cash discrepancies "
            "requires management approval."
        )

    if not discrepancy_reason:

        raise TreasuryValidationError(
            "A discrepancy reason is required "
            "before closing this session."
        )

    return {
        "has_discrepancy": True,
        "approved_by_id": user.pk,
        "discrepancy_reason": discrepancy_reason,
    }



from django.utils import timezone

from .exceptions import (
    SessionAlreadyClosedError,
    InvalidCashSessionError,
)


@transaction.atomic
def close_cash_session(
    *,
    user,
    session_id,
    discrepancy_reason="",
):

    from .counts import validate_required_session_counts

    user = lock_operation_user(user)

    session_id = validate_positive_id(
        session_id,
        field_name="Session ID",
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

    if session.status == CashSession.Status.CLOSED:

        raise SessionAlreadyClosedError(
            "This cash session is already closed."
        )

    if session.status != CashSession.Status.OPEN:

        raise InvalidCashSessionError(
            "Only open cash sessions can be closed."
        )

    if session.business_date != timezone.localdate():

        raise InvalidCashSessionError(
            "Historical cash sessions require "
            "the management recovery workflow."
        )

    return _finalize_cash_session(
        user=user,
        session=session,
        discrepancy_reason=discrepancy_reason,
    )


def _finalize_cash_session(
    *,
    user,
    session,
    discrepancy_reason="",
):

    from .counts import validate_required_session_counts

    count_results = validate_required_session_counts(
        user=user,
        session=session,
    )

    approval = validate_session_closing_approval(
        user=user,
        count_results=count_results,
        discrepancy_reason=discrepancy_reason,
    )

    closed_at = timezone.now()

    session.status = CashSession.Status.CLOSED

    session.closed_by = user

    session.closed_at = closed_at

    session.has_discrepancy = approval[
        "has_discrepancy"
    ]

    session.discrepancy_reason = approval[
        "discrepancy_reason"
    ]

    session.discrepancy_approved_by_id = approval[
        "approved_by_id"
    ]

    session.discrepancy_approved_at = (
        closed_at
        if approval["has_discrepancy"]
        else None
    )

    session.save(
        update_fields=[
            "status",
            "closed_by",
            "closed_at",
            "has_discrepancy",
            "discrepancy_reason",
            "discrepancy_approved_by",
            "discrepancy_approved_at",
        ],
    )

    return session
