from rest_framework import status
from rest_framework.response import Response

from .services.exceptions import (
    ExpensePermissionError,
    ExpenseNotFoundError,
    ExpenseConflictError,
    ExpenseValidationError,
)


def expense_error_response(exc):

    if isinstance(exc, ExpensePermissionError):

        response_status = status.HTTP_403_FORBIDDEN

        code = "permission_denied"

    elif isinstance(exc, ExpenseNotFoundError):

        response_status = status.HTTP_404_NOT_FOUND

        code = "expense_not_found"

    elif isinstance(exc, ExpenseConflictError):

        response_status = status.HTTP_409_CONFLICT

        code = "expense_conflict"

    elif isinstance(exc, ExpenseValidationError):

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
