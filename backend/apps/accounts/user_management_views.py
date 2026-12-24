import logging

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import DatabaseError
from django.db.models import Q
from django.http import Http404
from django.shortcuts import get_object_or_404
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache

from rest_framework import serializers, status
from rest_framework.pagination import PageNumberPagination
from rest_framework.parsers import JSONParser
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsOwner

from apps.accounts.services.user_management import (
    create_managed_user,
    update_managed_user_profile,
    change_managed_user_role,
    set_managed_user_active,
)

from apps.accounts.user_management_serializers import (
    ManagedUserSerializer,
    UserListQuerySerializer,
    CreateManagedUserSerializer,
    UpdateManagedUserProfileSerializer,
    ChangeManagedUserRoleSerializer,
    ChangeManagedUserStatusSerializer,
)


User = get_user_model()

logger = logging.getLogger(__name__)


class ManagedUserPagination(PageNumberPagination):

    page_size = 25

    page_size_query_param = "page_size"

    max_page_size = 100


@method_decorator(never_cache, name="dispatch")
class ManagedUserAPIView(APIView):

    permission_classes = [IsOwner]
    parser_classes = [JSONParser]

    def execute_service(self, service, **arguments):

        try:

            return service(**arguments)

        except DjangoValidationError as error:

            if hasattr(error, "message_dict"):

                detail = error.message_dict

            else:

                detail = {
                    "non_field_errors": error.messages,
                }

            raise serializers.ValidationError(
                detail,
            ) from error

        except User.DoesNotExist as error:

            raise Http404(
                "User not found."
            ) from error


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
                    "Temporary user management database conflict."
                )

                return Response(
                    {
                        "detail": (
                            "A temporary database conflict occurred. "
                            "Please retry."
                        ),
                    },
                    status=status.HTTP_503_SERVICE_UNAVAILABLE,
                )

            logger.error(
                "Unexpected user management database error."
            )

            return Response(
                {
                    "detail": (
                        "Unable to complete the user management request."
                    ),
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        return super().handle_exception(exc)


class ManagedUserListCreateView(ManagedUserAPIView):

    def get(self, request):

        query = UserListQuerySerializer(
            data=request.query_params,
        )

        query.is_valid(raise_exception=True)

        filters = query.validated_data

        users = User.objects.all()

        search = filters.get("search", "")

        if search:

            users = users.filter(
                Q(username__icontains=search)
                | Q(first_name__icontains=search)
                | Q(last_name__icontains=search)
                | Q(email__icontains=search)
                | Q(phone_number__icontains=search)
            )

        if "role" in filters:

            users = users.filter(
                role=filters["role"],
            )

        if "is_active" in filters:

            users = users.filter(
                is_active=(
                    filters["is_active"] == "true"
                ),
            )

        users = users.order_by(
            "username",
            "pk",
        )

        paginator = ManagedUserPagination()

        page = paginator.paginate_queryset(
            users,
            request,
            view=self,
        )

        serializer = ManagedUserSerializer(
            page,
            many=True,
        )

        return paginator.get_paginated_response(
            serializer.data,
        )


    def post(self, request):

        serializer = CreateManagedUserSerializer(
            data=request.data,
        )

        serializer.is_valid(
            raise_exception=True,
        )

        user = self.execute_service(
            create_managed_user,
            actor_id=request.user.pk,
            **serializer.validated_data,
        )

        return Response(
            ManagedUserSerializer(user).data,
            status=status.HTTP_201_CREATED,
        )


class ManagedUserDetailView(ManagedUserAPIView):

    def get(self, request, user_id):

        user = get_object_or_404(
            User,
            pk=user_id,
        )

        return Response(
            ManagedUserSerializer(user).data,
        )


    def patch(self, request, user_id):

        serializer = UpdateManagedUserProfileSerializer(
            data=request.data,
        )

        serializer.is_valid(
            raise_exception=True,
        )

        user = self.execute_service(
            update_managed_user_profile,
            actor_id=request.user.pk,
            user_id=user_id,
            changes=dict(
                serializer.validated_data,
            ),
        )

        return Response(
            ManagedUserSerializer(user).data,
        )


class ManagedUserRoleView(ManagedUserAPIView):

    def post(self, request, user_id):

        serializer = ChangeManagedUserRoleSerializer(
            data=request.data,
        )

        serializer.is_valid(
            raise_exception=True,
        )

        user = self.execute_service(
            change_managed_user_role,
            actor_id=request.user.pk,
            user_id=user_id,
            **serializer.validated_data,
        )

        return Response(
            ManagedUserSerializer(user).data,
        )


class ManagedUserStatusView(ManagedUserAPIView):

    def post(self, request, user_id):

        serializer = ChangeManagedUserStatusSerializer(
            data=request.data,
        )

        serializer.is_valid(
            raise_exception=True,
        )

        user = self.execute_service(
            set_managed_user_active,
            actor_id=request.user.pk,
            user_id=user_id,
            **serializer.validated_data,
        )

        return Response(
            ManagedUserSerializer(user).data,
        )
