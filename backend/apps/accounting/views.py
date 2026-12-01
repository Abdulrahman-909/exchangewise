import logging

from django.db import DatabaseError
from django.shortcuts import render

# Create your views here.

from rest_framework import generics, status
from rest_framework.filters import SearchFilter, OrderingFilter
from rest_framework.response import Response
from rest_framework.views import APIView
from django_filters.rest_framework import DjangoFilterBackend

from apps.accounts.permissions import CanManageAccounting

from apps.accounting.models import Account

from apps.accounting.serializers import (
    AccountSerializer,
    AccountBalanceSerializer,
    BalanceQuerySerializer,
    AccountBalanceQuerySerializer,
)

from apps.accounting.services.balances import (
    get_account_totals,
    get_all_account_balances,
)

from apps.accounting.services.exceptions import (
    AccountNotFoundError,
    InvalidAccountError,
    InvalidJournalEntryError,
)


class StableOrderingFilter(OrderingFilter):

    def get_ordering(self, request, queryset, view):

        ordering = super().get_ordering(
            request,
            queryset,
            view,
        )

        if not ordering:
            return ("id",)

        ordering = list(ordering)

        if not any(
            field.lstrip("-") in {"id", "pk"}
            for field in ordering
        ):

            tie_breaker = (
                "-id"
                if ordering[0].startswith("-")
                else "id"
            )

            ordering.append(tie_breaker)

        return tuple(ordering)


class AccountListView(generics.ListAPIView):

    serializer_class = AccountSerializer

    permission_classes = (
        CanManageAccounting,
    )

    filter_backends = (
        DjangoFilterBackend,
        SearchFilter,
        StableOrderingFilter,
    )

    filterset_fields = (
        "account_type",
        "currency",
        "parent",
        "is_active",
        "is_postable",
        "is_system",
    )

    search_fields = (
        "code",
        "name_en",
        "name_fa",
        "currency__code",
    )

    ordering_fields = (
        "code",
        "name_en",
        "account_type",
        "created_at",
    )

    ordering = ("code",)

    def get_queryset(self):

        return Account.objects.select_related(
            "currency",
            "parent",
        ).all()


class AccountDetailView(generics.RetrieveAPIView):

    serializer_class = AccountSerializer

    permission_classes = (
        CanManageAccounting,
    )

    def get_queryset(self):

        return Account.objects.select_related(
            "currency",
            "parent",
        ).all()


class AccountBalanceView(APIView):

    permission_classes = (
        CanManageAccounting,
    )

    def get(self, request, pk):

        query = AccountBalanceQuerySerializer(
            data=request.query_params,
        )

        query.is_valid(raise_exception=True)

        try:

            balance = get_account_totals(
                account_id=pk,
                **query.validated_data,
            )

        except AccountNotFoundError:

            return Response(
                {"detail": "Account not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        except (
            InvalidAccountError,
            InvalidJournalEntryError,
        ) as exc:

            return Response(
                {"detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = AccountBalanceSerializer(
            balance,
        )

        return Response(serializer.data)


class AccountBalanceListView(APIView):

    permission_classes = (
        CanManageAccounting,
    )

    def get(self, request):

        query = BalanceQuerySerializer(
            data=request.query_params,
        )

        query.is_valid(raise_exception=True)

        try:

            balances = get_all_account_balances(
                **query.validated_data,
            )

        except InvalidJournalEntryError as exc:

            return Response(
                {"detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = AccountBalanceSerializer(
            balances,
            many=True,
        )

        return Response(serializer.data)

from django.db.models import Prefetch
import django_filters

from apps.accounting.models import (
    JournalEntry,
    JournalEntryLine,
)

from apps.accounting.serializers import (
    JournalEntryListSerializer,
    JournalEntryDetailSerializer,
)


from django import forms


class JournalDateRangeForm(forms.Form):

    def clean(self):

        cleaned_data = super().clean()

        date_from = cleaned_data.get("date_from")
        date_to = cleaned_data.get("date_to")

        if (
            date_from is not None
            and date_to is not None
            and date_from > date_to
        ):

            self.add_error(
                "date_to",
                "End date cannot precede start date.",
            )

        return cleaned_data


class JournalEntryFilter(django_filters.FilterSet):

    date_from = django_filters.DateFilter(
        field_name="entry_date",
        lookup_expr="gte",
    )

    date_to = django_filters.DateFilter(
        field_name="entry_date",
        lookup_expr="lte",
    )

    account = django_filters.ModelChoiceFilter(
        field_name="lines__account",
        queryset=Account.objects.all(),
        distinct=True,
    )

    class Meta:

        model = JournalEntry

        form = JournalDateRangeForm

        fields = (
            "status",
            "source_type",
            "source_reference",
            "created_by",
            "posted_by",
            "reversal_of",
        )


class JournalEntryListView(generics.ListAPIView):

    serializer_class = JournalEntryListSerializer

    permission_classes = (
        CanManageAccounting,
    )

    filter_backends = (
        DjangoFilterBackend,
        SearchFilter,
        StableOrderingFilter,
    )

    filterset_class = JournalEntryFilter

    search_fields = (
        "entry_number",
        "description",
        "source_reference",
    )

    ordering_fields = (
        "id",
        "entry_number",
        "entry_date",
        "created_at",
        "posted_at",
    )

    ordering = (
        "-entry_date",
        "-id",
    )

    def get_queryset(self):

        return JournalEntry.objects.select_related(
            "created_by",
            "posted_by",
        ).all()


class JournalEntryDetailView(
    generics.RetrieveAPIView
):

    serializer_class = JournalEntryDetailSerializer

    permission_classes = (
        CanManageAccounting,
    )

    def get_queryset(self):

        lines = JournalEntryLine.objects.select_related(
            "account",
            "account__currency",
        ).order_by(
            "line_number",
        )

        return JournalEntry.objects.select_related(
            "created_by",
            "posted_by",
        ).prefetch_related(
            Prefetch(
                "lines",
                queryset=lines,
            )
        ).all()

from django.shortcuts import get_object_or_404

from apps.accounting.serializers import (
    JournalEntryCreateSerializer,
    JournalReversalSerializer,
)

from apps.accounting.services.posting import (
    post_journal_entry,
)

from apps.accounting.services.reversal import (
    reverse_journal_entry,
)

from apps.accounting.services.exceptions import (
    AccountingError,
    AccountingPermissionError,
    DuplicateTransactionError,
    AlreadyReversedError,
)


logger = logging.getLogger(__name__)


def database_error_response(exc):

    cause = exc.__cause__

    sqlstate = (
        getattr(cause, "sqlstate", None)
        or getattr(cause, "pgcode", None)
    )

    if sqlstate in {"40P01", "55P03", "40001"}:

        logger.warning(
            "Temporary accounting database conflict: %s",
            sqlstate,
        )

        return Response(
            {
                "detail": (
                    "Temporary database conflict. "
                    "Please retry the same request."
                ),
                "code": "database_conflict",
            },
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
            headers={"Retry-After": "1"},
        )

    logger.exception(
        "Unexpected accounting database error."
    )

    return Response(
        {
            "detail": "An internal database error occurred.",
            "code": "database_error",
        },
        status=status.HTTP_500_INTERNAL_SERVER_ERROR,
    )


def accounting_error_response(exc):

    if isinstance(exc, AccountingPermissionError):

        response_status = status.HTTP_403_FORBIDDEN

    elif isinstance(
        exc,
        (
            DuplicateTransactionError,
            AlreadyReversedError,
        ),
    ):

        response_status = status.HTTP_409_CONFLICT

    else:

        response_status = status.HTTP_400_BAD_REQUEST

    return Response(
        {"detail": str(exc)},
        status=response_status,
    )


class JournalEntryListCreateView(
    JournalEntryListView
):

    def get_serializer_class(self):

        if self.request.method == "POST":

            return JournalEntryCreateSerializer

        return JournalEntryListSerializer

    def post(self, request, *args, **kwargs):

        serializer = JournalEntryCreateSerializer(
            data=request.data,
        )

        serializer.is_valid(
            raise_exception=True,
        )

        try:

            entry = post_journal_entry(
                user=request.user,
                **serializer.validated_data,
            )

        except AccountingError as exc:

            return accounting_error_response(exc)

        except DatabaseError as exc:

            return database_error_response(exc)

        entry = (
            JournalEntryDetailView()
            .get_queryset()
            .get(pk=entry.pk)
        )

        output = JournalEntryDetailSerializer(
            entry,
            context={"request": request},
        )

        return Response(
            output.data,
            status=status.HTTP_200_OK,
        )


class JournalEntryReversalView(APIView):

    permission_classes = (
        CanManageAccounting,
    )

    def post(self, request, pk):

        get_object_or_404(
            JournalEntry,
            pk=pk,
        )

        serializer = JournalReversalSerializer(
            data=request.data,
        )

        serializer.is_valid(
            raise_exception=True,
        )

        try:

            reversal = reverse_journal_entry(
                user=request.user,
                entry_id=pk,
                **serializer.validated_data,
            )

        except AccountingError as exc:

            return accounting_error_response(exc)

        except DatabaseError as exc:

            return database_error_response(exc)

        reversal = (
            JournalEntryDetailView()
            .get_queryset()
            .get(pk=reversal.pk)
        )

        output = JournalEntryDetailSerializer(
            reversal,
            context={"request": request},
        )

        return Response(
            output.data,
            status=status.HTTP_201_CREATED,
        )
