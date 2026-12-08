from django.core.paginator import Paginator, EmptyPage
from django.utils import timezone

from rest_framework import status
from rest_framework.exceptions import NotFound
from rest_framework.response import Response

from apps.currencies.models import ExchangeRate
from apps.treasury.views import TreasuryAPIView

from .models import ExchangeTransaction
from .permissions import CanViewExchange, CanManageExchange
from .api_errors import exchange_error_response

from .serializers import (
    ExchangeCreateSerializer,
    ExchangePreviewSerializer,
    ExchangeFilterSerializer,
    ExchangeResponseSerializer,
)

from .services.calculations import (
    calculate_quote_amount,
    ExchangeCalculationError,
)

from .services.transactions import (
    execute_exchange,
    ExchangeError,
    ExchangeConflictError,
)


def exchange_queryset():

    return ExchangeTransaction.objects.select_related(
        "session__register",
        "base_currency",
        "quote_currency",
        "created_by",
        "incoming_movement__journal_entry",
        "outgoing_movement__journal_entry",
    ).order_by("-business_date", "-id")


class ExchangeAPIView(TreasuryAPIView):

    permission_classes = [CanViewExchange]

    def handle_exception(self, exc):

        if isinstance(
            exc,
            (ExchangeError, ExchangeCalculationError),
        ):
            return exchange_error_response(exc)

        return super().handle_exception(exc)


class ExchangeTransactionListCreateView(ExchangeAPIView):

    permission_classes = [CanManageExchange]

    def get(self, request):

        filters = self.validate_query(
            ExchangeFilterSerializer,
            request,
        )

        page_number = filters.pop("page")
        page_size = filters.pop("page_size")

        date_from = filters.pop("date_from", None)
        date_to = filters.pop("date_to", None)
        register_id = filters.pop("register_id", None)

        queryset = exchange_queryset().filter(**filters)

        if register_id is not None:
            queryset = queryset.filter(
                session__register_id=register_id,
            )

        if date_from is not None:
            queryset = queryset.filter(
                business_date__gte=date_from,
            )

        if date_to is not None:
            queryset = queryset.filter(
                business_date__lte=date_to,
            )

        paginator = Paginator(queryset, page_size)

        try:
            page = paginator.page(page_number)

        except EmptyPage as exc:
            raise NotFound(
                "Exchange history page does not exist."
            ) from exc

        return Response({
            "count": paginator.count,
            "page": page.number,
            "page_size": page_size,
            "total_pages": paginator.num_pages,
            "has_next": page.has_next(),
            "has_previous": page.has_previous(),
            "results": ExchangeResponseSerializer(
                page.object_list,
                many=True,
            ).data,
        })

    def post(self, request):

        data = self.validate_input(
            ExchangeCreateSerializer,
            request.data,
        )

        result = execute_exchange(
            user=request.user,
            **data,
        )

        return Response(
            ExchangeResponseSerializer(result).data,
            status=status.HTTP_200_OK,
        )


class ExchangeTransactionDetailView(ExchangeAPIView):

    def get(self, request, transaction_id):

        transaction_id = self.validate_id(transaction_id)

        result = exchange_queryset().filter(
            pk=transaction_id,
        ).first()

        if result is None:
            raise NotFound("Exchange transaction not found.")

        return Response(
            ExchangeResponseSerializer(result).data,
        )


class ExchangePreviewView(ExchangeAPIView):

    permission_classes = [CanManageExchange]

    def post(self, request):

        data = self.validate_input(
            ExchangePreviewSerializer,
            request.data,
        )

        rate = ExchangeRate.objects.select_related(
            "base_currency",
            "quote_currency",
        ).filter(
            pk=data["exchange_rate_id"],
        ).first()

        if rate is None:
            raise NotFound("Exchange rate not found.")

        now = timezone.now()

        if rate.effective_at > now:
            raise ExchangeError("Future exchange rate.")

        if (
            not rate.base_currency.is_active
            or not rate.quote_currency.is_active
        ):
            raise ExchangeError(
                "Both currencies must be active."
            )

        latest_rate = ExchangeRate.objects.filter(
            base_currency_id=rate.base_currency_id,
            quote_currency_id=rate.quote_currency_id,
            effective_at__lte=now,
        ).order_by("-effective_at", "-pk").first()

        if latest_rate is None or latest_rate.pk != rate.pk:
            raise ExchangeConflictError(
                "Exchange rate changed. Refresh and try again."
            )

        transaction_type = data["transaction_type"]
        base_amount = data["base_amount"]

        applied_rate = (
            rate.buy_rate
            if transaction_type == "buy"
            else rate.sell_rate
        )

        quote_amount = calculate_quote_amount(
            base_amount=base_amount,
            applied_rate=applied_rate,
            unit_quantity=rate.unit_quantity,
            base_decimal_places=rate.base_currency.decimal_places,
            quote_decimal_places=rate.quote_currency.decimal_places,
        )

        if transaction_type == "buy":

            incoming_currency = rate.base_currency.code
            incoming_amount = base_amount

            outgoing_currency = rate.quote_currency.code
            outgoing_amount = quote_amount

        else:

            incoming_currency = rate.quote_currency.code
            incoming_amount = quote_amount

            outgoing_currency = rate.base_currency.code
            outgoing_amount = base_amount

        return Response({
            "transaction_type": transaction_type,
            "exchange_rate_id": rate.pk,
            "base_currency_id": rate.base_currency_id,
            "quote_currency_id": rate.quote_currency_id,
            "base_currency": rate.base_currency.code,
            "quote_currency": rate.quote_currency.code,
            "base_amount": format(base_amount, "f"),
            "quote_amount": format(quote_amount, "f"),
            "applied_rate": format(applied_rate, "f"),
            "unit_quantity": rate.unit_quantity,
            "incoming_currency": incoming_currency,
            "incoming_amount": format(incoming_amount, "f"),
            "outgoing_currency": outgoing_currency,
            "outgoing_amount": format(outgoing_amount, "f"),
            "calculated_at": now.isoformat(),
        })
