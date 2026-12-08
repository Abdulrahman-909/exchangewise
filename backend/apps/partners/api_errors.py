from rest_framework import status
from rest_framework.response import Response

from .services.exceptions import (
    PartnerError,
    PartnerPermissionError,
    PartnerValidationError,
    PartnerNotFoundError,
    PartnerConflictError,
)


def partner_error_response(exc):

    if isinstance(exc, PartnerPermissionError):
        response_status = status.HTTP_403_FORBIDDEN
        code = "permission_denied"

    elif isinstance(exc, PartnerNotFoundError):
        response_status = status.HTTP_404_NOT_FOUND
        code = "partner_not_found"

    elif isinstance(exc, PartnerConflictError):
        response_status = status.HTTP_409_CONFLICT
        code = "partner_conflict"

    elif isinstance(exc, PartnerValidationError):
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
