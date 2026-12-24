from rest_framework import serializers
from rest_framework.response import Response

from apps.accounts.permissions import IsActiveUser

from apps.accounts.services.user_management import (
    reset_managed_user_password,
    change_own_password,
)

from apps.accounts.throttles import (
    PasswordChangeThrottle,
    PasswordResetThrottle,
)

from apps.accounts.user_management_serializers import (
    ResetManagedUserPasswordSerializer,
    ChangeOwnPasswordSerializer,
)

from apps.accounts.user_management_views import (
    ManagedUserAPIView,
)


class PasswordManagementAPIView(ManagedUserAPIView):

    def execute_service(self, service, **arguments):

        try:

            return super().execute_service(
                service,
                **arguments,
            )

        except serializers.ValidationError as error:

            if (
                isinstance(error.detail, dict)
                and "password" in error.detail
            ):

                detail = dict(error.detail)

                detail["new_password"] = detail.pop(
                    "password",
                )

                raise serializers.ValidationError(
                    detail,
                ) from error

            raise


class ManagedUserPasswordResetView(PasswordManagementAPIView):

    throttle_classes = [
        PasswordResetThrottle,
    ]

    def post(self, request, user_id):

        serializer = ResetManagedUserPasswordSerializer(
            data=request.data,
        )

        serializer.is_valid(
            raise_exception=True,
        )

        self.execute_service(
            reset_managed_user_password,
            actor_id=request.user.pk,
            user_id=user_id,
            **serializer.validated_data,
        )

        return Response({
            "message": (
                "Password reset successfully. "
                "The user must log in again."
            ),
        })


class ChangeOwnPasswordView(PasswordManagementAPIView):

    permission_classes = [
        IsActiveUser,
    ]

    throttle_classes = [
        PasswordChangeThrottle,
    ]

    def post(self, request):

        serializer = ChangeOwnPasswordSerializer(
            data=request.data,
        )

        serializer.is_valid(
            raise_exception=True,
        )

        self.execute_service(
            change_own_password,
            actor_id=request.user.pk,
            **serializer.validated_data,
        )

        return Response({
            "message": (
                "Password changed successfully. "
                "Please log in again."
            ),
        })
