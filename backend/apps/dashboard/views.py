import logging

from django.contrib.auth import get_user_model
from django.db import connection, transaction, DatabaseError

from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache

from rest_framework import status
from rest_framework.exceptions import (
    NotAuthenticated,
    ValidationError,
)

from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import (
    IsActiveUser,
    CanViewReports,
)

from apps.treasury.permissions import CanViewTreasury
from apps.exchange.permissions import CanViewExchange
from apps.remittances.permissions import CanViewRemittances
from apps.customers.permissions import CanViewCustomers
from apps.partners.permissions import CanViewPartners

from .serializers import DashboardSerializer

from .services import (
    get_financial_summary,
    get_exchange_activity,
    get_remittance_activity,
    get_treasury_summary,
    get_customer_summary,
    get_partner_summary,
    get_recent_exchange_activity,
    get_recent_remittance_activity,
    get_recent_treasury_activity,
    get_financial_trend,
)


User = get_user_model()

logger = logging.getLogger(__name__)


@method_decorator(never_cache, name="dispatch")
class DashboardView(APIView):

    permission_classes = (
        IsActiveUser,
    )

    http_method_names = [
        "get",
        "head",
        "options",
    ]

    def allowed(self, permission_class, request):

        return permission_class().has_permission(
            request,
            self,
        )

    def get(self, request):

        if request.query_params:

            raise ValidationError({

                "detail": (
                    "The dashboard reports the current "
                    "business date and accepts no query parameters."
                ),
            })

        business_date = timezone.localdate()

        with transaction.atomic():

            # All financial queries must observe the same
            # committed database snapshot.

            with connection.cursor() as cursor:

                cursor.execute(
                    "SET TRANSACTION ISOLATION LEVEL "
                    "REPEATABLE READ READ ONLY"
                )

            try:

                current_user = User.objects.get(
                    pk=request.user.pk,
                )

            except User.DoesNotExist:

                raise NotAuthenticated(
                    "Authentication is required."
                )

            if (

                not current_user.is_active

                or current_user.session_revision
                != request.user.session_revision

            ):

                raise NotAuthenticated(
                    "Your session is no longer valid."
                )

            request.user = current_user

            sections = {}

            if self.allowed(
                CanViewTreasury,
                request,
            ):

                sections["treasury"] = {

                    **get_treasury_summary(
                        business_date=business_date,
                    ),

                    "recent_activity":
                        get_recent_treasury_activity(
                            business_date=business_date,
                        ),
                }

            if self.allowed(
                CanViewExchange,
                request,
            ):

                sections["exchange"] = {

                    **get_exchange_activity(
                        business_date=business_date,
                    ),

                    "recent_activity":
                        get_recent_exchange_activity(
                            business_date=business_date,
                        ),
                }

            if self.allowed(
                CanViewRemittances,
                request,
            ):

                sections["remittances"] = {

                    **get_remittance_activity(
                        business_date=business_date,
                    ),

                    "recent_activity":
                        get_recent_remittance_activity(
                            business_date=business_date,
                        ),
                }

            if self.allowed(
                CanViewCustomers,
                request,
            ):

                sections["customers"] = (
                    get_customer_summary(
                        business_date=business_date,
                    )
                )

            if self.allowed(
                CanViewPartners,
                request,
            ):

                sections["partners"] = (
                    get_partner_summary(
                        business_date=business_date,
                    )
                )

            if self.allowed(
                CanViewReports,
                request,
            ):

                sections["financial"] = (
                    get_financial_summary(
                        business_date=business_date,
                    )
                )

                sections["financial_trend"] = (
                    get_financial_trend(
                        business_date=business_date,
                    )
                )

            result = {

                "business_date": business_date,

                "generated_at": timezone.now(),

                "sections": sections,
            }

            data = DashboardSerializer(result).data

        return Response(
            data,
            status=status.HTTP_200_OK,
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
                    "Temporary dashboard database conflict."
                )

                return Response(
                    {
                        "detail": (
                            "A temporary database conflict "
                            "occurred. Please retry."
                        ),
                    },
                    status=status.HTTP_503_SERVICE_UNAVAILABLE,
                )

            logger.error(
                "Unexpected dashboard database error."
            )

            return Response(
                {
                    "detail": (
                        "Unable to load the dashboard."
                    ),
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        return super().handle_exception(exc)
