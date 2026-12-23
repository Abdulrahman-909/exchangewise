from decimal import Decimal

from django.db.models import DecimalField, F, Q, Sum

from rest_framework import status
from rest_framework.response import Response

from .models import CustomerTransaction

from .permissions import CanManageCustomers

from .views import (
    CustomerAPIView,
    get_object,
    paginate,
)

from .transaction_serializers import (
    CustomerTransactionCreateSerializer,
    CustomerReversalSerializer,
    CustomerTransactionFilterSerializer,
    CustomerTransactionResponseSerializer,
)

from .services.transactions import (
    record_customer_transaction,
    reverse_customer_transaction,
)


def transaction_queryset():

    return (
        CustomerTransaction.objects
        .select_related(
            "customer_account__customer",
            "customer_account__currency",
            "session__register",
            "cash_transaction__journal_entry",
            "created_by",
            "reversal",
        )
        .annotate(
            effective_repaid=Sum(
                "repayments__amount",
                filter=Q(
                    repayments__operation="repayment",
                    repayments__reversal__isnull=True,
                ),
                default=Decimal("0"),
                output_field=DecimalField(
                    max_digits=40,
                    decimal_places=6,
                ),
            ),
        )
        .order_by("-business_date", "-id")
    )


class CustomerTransactionListCreateView(CustomerAPIView):

    permission_classes = [CanManageCustomers]

    def get(self, request):

        filters = self.validate_query(
            CustomerTransactionFilterSerializer,
            request,
        )

        queryset = transaction_queryset()

        filter_fields = {
            "reference": "reference",
            "customer_id": "customer_account__customer_id",
            "customer_account_id": "customer_account_id",
            "currency_id": "customer_account__currency_id",
            "operation": "operation",
            "date_from": "business_date__gte",
            "date_to": "business_date__lte",
        }

        for field, lookup in filter_fields.items():

            if field in filters:

                queryset = queryset.filter(
                    **{lookup: filters[field]}
                )

        if filters.get("outstanding_only"):

            queryset = queryset.filter(
                operation="loan",
                reversal__isnull=True,
                amount__gt=F("effective_repaid"),
            )

        return Response(
            paginate(
                queryset,
                filters,
                lambda rows:
                    CustomerTransactionResponseSerializer(
                        rows,
                        many=True,
                    ).data,
            )
        )

    def post(self, request):

        data = self.validate_input(
            CustomerTransactionCreateSerializer,
            request.data,
        )

        result = record_customer_transaction(
            user=request.user,
            **data,
        )

        result = transaction_queryset().get(
            pk=result.pk,
        )

        return Response(
            CustomerTransactionResponseSerializer(
                result,
            ).data,
            status=status.HTTP_201_CREATED,
        )


class CustomerTransactionDetailView(CustomerAPIView):

    def get(self, request, transaction_id):

        transaction_id = self.validate_id(
            transaction_id,
        )

        result = get_object(
            transaction_queryset(),
            transaction_id,
        )

        return Response(
            CustomerTransactionResponseSerializer(
                result,
            ).data,
        )


class CustomerTransactionReverseView(CustomerAPIView):

    permission_classes = [CanManageCustomers]

    def post(self, request, transaction_id):

        transaction_id = self.validate_id(
            transaction_id,
        )

        data = self.validate_input(
            CustomerReversalSerializer,
            request.data,
        )

        result = reverse_customer_transaction(
            user=request.user,
            transaction_id=transaction_id,
            **data,
        )

        result = transaction_queryset().get(
            pk=result.pk,
        )

        return Response(
            CustomerTransactionResponseSerializer(
                result,
            ).data,
            status=status.HTTP_201_CREATED,
        )
