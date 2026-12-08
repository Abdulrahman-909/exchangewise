from rest_framework import status
from rest_framework.response import Response

from .services.calculations import ExchangeCalculationError

from .services.transactions import (
    ExchangeError,
    ExchangePermissionError,
    ExchangeConflictError,
)


def exchange_error_response(exc):

    if isinstance(exc, ExchangePermissionError):

        response_status = status.HTTP_403_FORBIDDEN
        code = "permission_denied"

    elif isinstance(exc, ExchangeConflictError):

        response_status = status.HTTP_409_CONFLICT
        code = "exchange_conflict"

    elif isinstance(
        exc,
        (ExchangeError, ExchangeCalculationError),
    ):

        response_status = status.HTTP_400_BAD_REQUEST
        code = "validation_error"

    else:

        raise exc

    return Response(
        {
            "detail": str(exc),
            "code": code,
        },
        status=response_status,
    )
