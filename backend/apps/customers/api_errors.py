from rest_framework import status
from rest_framework.response import Response

from .services.exceptions import (
    CustomerError,
    CustomerPermissionError,
    CustomerValidationError,
    CustomerNotFoundError,
    CustomerConflictError,
)


def customer_error_response(exc):

    if isinstance(exc, CustomerPermissionError):
        response_status = status.HTTP_403_FORBIDDEN
        code = "permission_denied"

    elif isinstance(exc, CustomerNotFoundError):
        response_status = status.HTTP_404_NOT_FOUND
        code = "customer_not_found"

    elif isinstance(exc, CustomerConflictError):
        response_status = status.HTTP_409_CONFLICT
        code = "customer_conflict"

    elif isinstance(exc, CustomerValidationError):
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
