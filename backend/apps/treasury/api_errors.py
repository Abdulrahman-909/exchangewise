import logging

from rest_framework import status
from rest_framework.response import Response

from .services.exceptions import (
    TreasuryPermissionError,
    TreasuryValidationError,
    TreasuryAccountingError,
    CashRegisterNotFoundError,
    RegisterAccountNotFoundError,
    CashSessionNotFoundError,
    CashTransactionNotFoundError,
    SessionAlreadyOpenError,
    SessionAlreadyClosedError,
    SessionNotOpenError,
    DuplicateDailySessionError,
    DuplicateCashTransactionError,
    DuplicateCashCountError,
    MissingCashCountError,
    InsufficientCashBalanceError,
)


logger = logging.getLogger(__name__)


NOT_FOUND_ERRORS = (
    CashRegisterNotFoundError,
    RegisterAccountNotFoundError,
    CashSessionNotFoundError,
    CashTransactionNotFoundError,
)


CONFLICT_ERRORS = (
    SessionAlreadyOpenError,
    SessionAlreadyClosedError,
    SessionNotOpenError,
    DuplicateDailySessionError,
    DuplicateCashTransactionError,
    DuplicateCashCountError,
    MissingCashCountError,
    InsufficientCashBalanceError,
)


def treasury_error_response(exc):

    if isinstance(exc, TreasuryPermissionError):

        response_status = status.HTTP_403_FORBIDDEN
        code = "permission_denied"

    elif isinstance(exc, NOT_FOUND_ERRORS):

        response_status = status.HTTP_404_NOT_FOUND
        code = "not_found"

    elif isinstance(exc, CONFLICT_ERRORS):

        response_status = status.HTTP_409_CONFLICT
        code = "treasury_conflict"

    elif isinstance(exc, TreasuryValidationError):

        response_status = status.HTTP_400_BAD_REQUEST
        code = "validation_error"

    elif isinstance(exc, TreasuryAccountingError):

        logger.error(
            "Treasury accounting consistency failure.",
            exc_info=(type(exc), exc, exc.__traceback__),
        )

        return Response(
            {
                "detail": (
                    "The treasury operation could not be "
                    "completed due to an accounting error."
                ),
                "code": "accounting_error",
            },
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    else:

        logger.error(
            "Unexpected treasury service error.",
            exc_info=(type(exc), exc, exc.__traceback__),
        )

        return Response(
            {
                "detail": "An internal treasury error occurred.",
                "code": "treasury_error",
            },
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    return Response(
        {
            "detail": str(exc),
            "code": code,
        },
        status=response_status,
    )


def database_error_response(exc):

    cause = exc.__cause__

    sqlstate = (
        getattr(cause, "sqlstate", None)
        or getattr(cause, "pgcode", None)
    )

    if sqlstate in {"40P01", "55P03", "40001"}:

        logger.warning(
            "Temporary treasury database conflict: %s",
            sqlstate,
        )

        return Response(
            {
                "detail": (
                    "Temporary database conflict. "
                    "Please retry the same request."
                ),
                "code": "database_conflict",
            },
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
            headers={"Retry-After": "1"},
        )

    logger.error(
        "Unexpected treasury database error.",
        exc_info=(type(exc), exc, exc.__traceback__),
    )

    return Response(
        {
            "detail": "An internal database error occurred.",
            "code": "database_error",
        },
        status=status.HTTP_500_INTERNAL_SERVER_ERROR,
    )
