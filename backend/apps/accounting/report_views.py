from django.db import DatabaseError

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import (
    CanManageAccounting,
)

from apps.accounting.views import (
    database_error_response,
)

from apps.accounting.services.exceptions import (
    InvalidCurrencyError,
    InvalidJournalEntryError,
)

from apps.accounting.services.reports import (
    get_trial_balance,
)

from apps.accounting.services.profit_loss import (
    get_profit_and_loss,
)

from apps.accounting.services.balance_sheet import (
    get_balance_sheet,
)

from apps.accounting.services.daily_reports import (
    get_daily_financial_report,
)

from apps.accounting.report_serializers import (
    AsOfReportQuerySerializer,
    ProfitLossQuerySerializer,
    DailyReportQuerySerializer,
    TrialBalanceReportSerializer,
    ProfitLossReportSerializer,
    BalanceSheetReportSerializer,
    DailyFinancialReportSerializer,
)


class FinancialReportView(APIView):

    permission_classes = (
        CanManageAccounting,
    )

    http_method_names = [
        "get",
        "head",
        "options",
    ]

    query_serializer_class = None

    response_serializer_class = None

    def generate_report(self, filters):

        raise NotImplementedError


    def finalize_response(
        self,
        request,
        response,
        *args,
        **kwargs,
    ):

        response = super().finalize_response(
            request,
            response,
            *args,
            **kwargs,
        )

        response["Cache-Control"] = "no-store"

        return response


    def get(self, request):

        query = self.query_serializer_class(
            data=request.query_params,
        )

        query.is_valid(
            raise_exception=True,
        )

        try:

            report = self.generate_report(
                query.validated_data,
            )

        except (
            InvalidCurrencyError,
            InvalidJournalEntryError,
        ) as exc:

            return Response(
                {
                    "detail": str(exc),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        except DatabaseError as exc:

            return database_error_response(
                exc,
            )

        serializer = self.response_serializer_class(
            report,
        )

        return Response(
            serializer.data,
            status=status.HTTP_200_OK,
        )


class TrialBalanceReportView(
    FinancialReportView
):

    query_serializer_class = (
        AsOfReportQuerySerializer
    )

    response_serializer_class = (
        TrialBalanceReportSerializer
    )

    def generate_report(self, filters):

        return get_trial_balance(
            **filters,
        )


class ProfitLossReportView(
    FinancialReportView
):

    query_serializer_class = (
        ProfitLossQuerySerializer
    )

    response_serializer_class = (
        ProfitLossReportSerializer
    )

    def generate_report(self, filters):

        return get_profit_and_loss(
            **filters,
        )


class BalanceSheetReportView(
    FinancialReportView
):

    query_serializer_class = (
        AsOfReportQuerySerializer
    )

    response_serializer_class = (
        BalanceSheetReportSerializer
    )

    def generate_report(self, filters):

        return get_balance_sheet(
            **filters,
        )


class DailyFinancialReportView(
    FinancialReportView
):

    query_serializer_class = (
        DailyReportQuerySerializer
    )

    response_serializer_class = (
        DailyFinancialReportSerializer
    )

    def generate_report(self, filters):

        return get_daily_financial_report(
            **filters,
        )
