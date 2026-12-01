
from django.db import transaction
from django.db.models import OuterRef, Subquery
from django.utils import timezone

from rest_framework import generics, status
from rest_framework.response import Response

from .models import Currency, ExchangeRate

from .permissions import (
    CanViewCurrencies,
    ExchangeRatePermission,
)

from .serializers import (
    CurrencySerializer,
    ExchangeRateSerializer,
    ExchangeRateCreateSerializer,
)


class CurrencyListView(generics.ListAPIView):

    queryset = Currency.objects.all()

    serializer_class = CurrencySerializer

    permission_classes = [CanViewCurrencies]

    filterset_fields = ("is_active",)

    search_fields = (
        "code",
        "name_en",
        "name_fa",
    )

    ordering_fields = (
        "code",
        "name_en",
        "created_at",
    )

    ordering = ("code",)


class ExchangeRateListCreateView(
    generics.ListCreateAPIView
):

    permission_classes = [ExchangeRatePermission]

    queryset = ExchangeRate.objects.select_related(
        "base_currency",
        "quote_currency",
        "created_by",
    )

    filterset_fields = (
        "base_currency",
        "quote_currency",
    )

    search_fields = (
        "base_currency__code",
        "quote_currency__code",
        "notes",
    )

    ordering_fields = (
        "effective_at",
        "created_at",
        "buy_rate",
        "sell_rate",
    )

    ordering = ("-effective_at", "-id")

    def get_serializer_class(self):

        if self.request.method == "POST":
            return ExchangeRateCreateSerializer

        return ExchangeRateSerializer

    @transaction.atomic
    def create(self, request, *args, **kwargs):

        serializer = self.get_serializer(
            data=request.data,
        )

        serializer.is_valid(raise_exception=True)

        exchange_rate = serializer.save(
            created_by=request.user,
        )

        output_serializer = ExchangeRateSerializer(
            exchange_rate,
            context=self.get_serializer_context(),
        )

        return Response(
            output_serializer.data,
            status=status.HTTP_201_CREATED,
        )


class CurrentExchangeRateListView(
    generics.ListAPIView
):

    serializer_class = ExchangeRateSerializer

    permission_classes = [ExchangeRatePermission]

    filterset_fields = (
        "base_currency",
        "quote_currency",
    )

    ordering_fields = (
        "effective_at",
        "buy_rate",
        "sell_rate",
    )

    ordering = (
        "base_currency__code",
        "quote_currency__code",
    )

    def get_queryset(self):

        now = timezone.now()

        latest_rate = ExchangeRate.objects.filter(
            base_currency_id=OuterRef(
                "base_currency_id"
            ),
            quote_currency_id=OuterRef(
                "quote_currency_id"
            ),
            effective_at__lte=now,
        ).order_by(
            "-effective_at",
            "-id",
        )

        return ExchangeRate.objects.filter(
            id=Subquery(
                latest_rate.values("id")[:1]
            ),
            base_currency__is_active=True,
            quote_currency__is_active=True,
        ).select_related(
            "base_currency",
            "quote_currency",
            "created_by",
        )


class ExchangeRateDetailView(
    generics.RetrieveAPIView
):

    serializer_class = ExchangeRateSerializer

    permission_classes = [ExchangeRatePermission]

    queryset = ExchangeRate.objects.select_related(
        "base_currency",
        "quote_currency",
        "created_by",
    )
