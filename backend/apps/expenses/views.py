from django.core.paginator import Paginator, EmptyPage
from django.db.models import Q

from rest_framework import status
from rest_framework.exceptions import NotFound
from rest_framework.response import Response

from apps.treasury.views import TreasuryAPIView

from .models import (
    IncomeExpenseCategory,
    IncomeExpenseTransaction,
)

from .permissions import (
    CanViewExpenses,
    CanManageExpenses,
)

from .api_errors import expense_error_response

from .serializers import (
    CategoryCreateSerializer,
    CategoryPatchSerializer,
    CategoryFilterSerializer,
    CategoryResponseSerializer,
    IncomeExpenseCreateSerializer,
    IncomeExpenseReversalSerializer,
    TransactionFilterSerializer,
    TransactionResponseSerializer,
)

from .services.categories import (
    create_category,
    update_category,
)

from .services.transactions import (
    record_transaction,
    reverse_transaction,
)

from .services.exceptions import ExpenseError


def category_queryset():

    return (

        IncomeExpenseCategory.objects

        .select_related("created_by")

        .order_by("kind", "code", "id")
    )


def transaction_queryset():

    return (

        IncomeExpenseTransaction.objects

        .select_related(

            "category",

            "currency",

            "session__register",

            "cash_transaction__journal_entry",

            "created_by",

            "reversal",
        )

        .order_by("-business_date", "-id")
    )


def get_object(queryset, object_id):

    result = queryset.filter(
        pk=object_id,
    ).first()

    if result is None:

        raise NotFound(
            "Requested record not found."
        )

    return result


def paginate(queryset, filters, serializer):

    paginator = Paginator(

        queryset,

        filters["page_size"],
    )

    try:

        page = paginator.page(
            filters["page"],
        )

    except EmptyPage as exc:

        raise NotFound(
            "Requested page does not exist."
        ) from exc

    return {

        "count": paginator.count,

        "page": page.number,

        "page_size": filters["page_size"],

        "total_pages": paginator.num_pages,

        "has_next": page.has_next(),

        "has_previous": page.has_previous(),

        "results": serializer(
            page.object_list,
            many=True,
        ).data,
    }


class ExpenseAPIView(TreasuryAPIView):

    permission_classes = [
        CanViewExpenses,
    ]

    def handle_exception(self, exc):

        if isinstance(exc, ExpenseError):

            return expense_error_response(exc)

        return super().handle_exception(exc)


class CategoryListCreateView(ExpenseAPIView):

    permission_classes = [
        CanManageExpenses,
    ]

    def get(self, request):

        filters = self.validate_query(
            CategoryFilterSerializer,
            request,
        )

        queryset = category_queryset()

        for field in ("kind", "is_active"):

            if field in filters:

                queryset = queryset.filter(
                    **{field: filters[field]}
                )

        search = filters.get("search")

        if search:

            queryset = queryset.filter(

                Q(code__icontains=search)

                | Q(name_en__icontains=search)

                | Q(name_fa__icontains=search)
            )

        return Response(

            paginate(

                queryset,

                filters,

                CategoryResponseSerializer,
            )
        )

    def post(self, request):

        data = self.validate_input(

            CategoryCreateSerializer,

            request.data,
        )

        category = create_category(

            user=request.user,

            **data,
        )

        return Response(

            CategoryResponseSerializer(
                category,
            ).data,

            status=status.HTTP_201_CREATED,
        )


class CategoryDetailView(ExpenseAPIView):

    permission_classes = [
        CanManageExpenses,
    ]

    def get(self, request, category_id):

        category = get_object(

            category_queryset(),

            self.validate_id(category_id),
        )

        return Response(

            CategoryResponseSerializer(
                category,
            ).data
        )

    def patch(self, request, category_id):

        category_id = self.validate_id(
            category_id,
        )

        data = self.validate_input(

            CategoryPatchSerializer,

            request.data,
        )

        category = update_category(

            user=request.user,

            category_id=category_id,

            **data,
        )

        return Response(

            CategoryResponseSerializer(
                category,
            ).data
        )


class TransactionListCreateView(ExpenseAPIView):

    permission_classes = [
        CanManageExpenses,
    ]

    def get(self, request):

        filters = self.validate_query(

            TransactionFilterSerializer,

            request,
        )

        queryset = transaction_queryset()

        filter_fields = {

            "reference": "reference",

            "category_id": "category_id",

            "category_kind": "category__kind",

            "currency_id": "currency_id",

            "operation": "operation",

            "date_from": "business_date__gte",

            "date_to": "business_date__lte",
        }

        for field, lookup in filter_fields.items():

            if field in filters:

                queryset = queryset.filter(
                    **{lookup: filters[field]}
                )

        search = filters.get("search")

        if search:

            queryset = queryset.filter(

                Q(category__code__icontains=search)

                | Q(category__name_en__icontains=search)

                | Q(category__name_fa__icontains=search)

                | Q(external_reference__icontains=search)

                | Q(notes__icontains=search)

                | Q(
                    cash_transaction__journal_entry__entry_number__icontains=search
                )
            )

        return Response(

            paginate(

                queryset,

                filters,

                TransactionResponseSerializer,
            )
        )

    def post(self, request):

        data = self.validate_input(

            IncomeExpenseCreateSerializer,

            request.data,
        )

        result = record_transaction(

            user=request.user,

            **data,
        )

        result = transaction_queryset().get(
            pk=result.pk,
        )

        return Response(

            TransactionResponseSerializer(
                result,
            ).data,

            status=status.HTTP_201_CREATED,
        )


class TransactionDetailView(ExpenseAPIView):

    def get(self, request, transaction_id):

        result = get_object(

            transaction_queryset(),

            self.validate_id(transaction_id),
        )

        return Response(

            TransactionResponseSerializer(
                result,
            ).data
        )


class TransactionReverseView(ExpenseAPIView):

    permission_classes = [
        CanManageExpenses,
    ]

    def post(self, request, transaction_id):

        transaction_id = self.validate_id(
            transaction_id,
        )

        data = self.validate_input(

            IncomeExpenseReversalSerializer,

            request.data,
        )

        result = reverse_transaction(

            user=request.user,

            transaction_id=transaction_id,

            **data,
        )

        result = transaction_queryset().get(
            pk=result.pk,
        )

        return Response(

            TransactionResponseSerializer(
                result,
            ).data,

            status=status.HTTP_201_CREATED,
        )
