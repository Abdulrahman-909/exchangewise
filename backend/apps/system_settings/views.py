import logging

from django.core.exceptions import ValidationError as DjangoValidationError

from django.db import DatabaseError

from django.utils.decorators import method_decorator

from django.views.decorators.cache import never_cache

from rest_framework import serializers, status

from rest_framework.parsers import JSONParser

from rest_framework.response import Response

from rest_framework.views import APIView

from apps.accounts.permissions import IsOwner

from apps.system_settings.serializers import (
    SystemSettingsSerializer,
    SystemSettingsUpdateSerializer,
)

from apps.system_settings.services import (
    SettingsConflictError,
    get_system_settings,
    update_system_settings,
)


logger = logging.getLogger(__name__)


@method_decorator(never_cache, name="dispatch")
class SystemSettingsView(APIView):

    permission_classes = [IsOwner]

    parser_classes = [JSONParser]


    def get(self, request):

        configuration = get_system_settings()

        return Response(
            SystemSettingsSerializer(
                configuration,
            ).data,
        )


    def patch(self, request):

        serializer = SystemSettingsUpdateSerializer(
            data=request.data,
        )

        serializer.is_valid(
            raise_exception=True,
        )

        changes = dict(
            serializer.validated_data,
        )

        expected_revision = changes.pop(
            "expected_revision",
        )

        try:

            configuration = update_system_settings(
                actor_id=request.user.pk,
                expected_revision=expected_revision,
                changes=changes,
            )

        except SettingsConflictError as error:

            return Response(
                {
                    "code": "settings_conflict",

                    "detail": str(error),

                    "current_revision": str(
                        error.current_revision,
                    ),
                },
                status=status.HTTP_409_CONFLICT,
            )

        except DjangoValidationError as error:

            detail = (
                error.message_dict
                if hasattr(error, "message_dict")
                else {
                    "non_field_errors": error.messages,
                }
            )

            raise serializers.ValidationError(
                detail,
            ) from error

        return Response(
            SystemSettingsSerializer(
                configuration,
            ).data,
        )


    def handle_exception(self, exc):

        if isinstance(exc, DatabaseError):

            cause = exc.__cause__

            sqlstate = (
                getattr(cause, "sqlstate", None)
                or getattr(cause, "pgcode", None)
            )

            if sqlstate in (
                "40P01",
                "40001",
                "55P03",
            ):

                logger.warning(
                    "Temporary system settings database conflict."
                )

                return Response(
                    {
                        "detail": (
                            "A temporary database conflict occurred. "
                            "Refresh settings before trying again."
                        ),
                    },
                    status=status.HTTP_503_SERVICE_UNAVAILABLE,
                )

            logger.error(
                "Unexpected system settings database error."
            )

            return Response(
                {
                    "detail": (
                        "Unable to complete the settings request."
                    ),
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        return super().handle_exception(exc)
