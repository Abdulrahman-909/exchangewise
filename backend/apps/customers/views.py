from django.core.paginator import Paginator, EmptyPage
from django.db.models import Q

from rest_framework import status
from rest_framework.exceptions import NotFound
from rest_framework.response import Response

from apps.treasury.views import TreasuryAPIView
from apps.accounting.services.balances import get_ledger_lines

from .models import Customer, CustomerAccount

from .permissions import (
    CanViewCustomers,
    CanManageCustomers,
)

from .api_errors import customer_error_response

from .serializers import (
    CustomerCreateSerializer,
    CustomerPatchSerializer,
    CustomerFilterSerializer,
    CustomerResponseSerializer,
    CustomerAccountCreateSerializer,
    CustomerAccountFilterSerializer,
    CustomerAccountResponseSerializer,
    CustomerBalanceFilterSerializer,
    CustomerStatementFilterSerializer,
)

from .services.management import (
    create_customer,
    update_customer,
)
from .services.accounts import create_customer_account
from .services.balances import get_customer_account_balance
from .services.exceptions import CustomerError


def customer_queryset():

    return Customer.objects.select_related(
        "created_by"
    ).order_by("code", "id")


def customer_account_queryset():

    return CustomerAccount.objects.select_related(
        "customer",
        "currency",
        "receivable_account",
        "payable_account",
    ).order_by("customer_id", "currency_id", "id")


def get_object(queryset, object_id):

    result = queryset.filter(pk=object_id).first()

    if result is None:
        raise NotFound("Requested record not found.")

    return result


def paginate(queryset, filters, serialize):

    paginator = Paginator(
        queryset,
        filters["page_size"],
    )

    try:
        page = paginator.page(filters["page"])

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
        "results": serialize(page.object_list),
    }


class CustomerAPIView(TreasuryAPIView):

    permission_classes = [CanViewCustomers]

    def handle_exception(self, exc):

        if isinstance(exc, CustomerError):
            return customer_error_response(exc)

        return super().handle_exception(exc)


class CustomerListCreateView(CustomerAPIView):

    permission_classes = [CanManageCustomers]

    def get(self, request):

        filters = self.validate_query(
            CustomerFilterSerializer,
            request,
        )

        queryset = customer_queryset()

        search = filters.get("search")

        if search:
            queryset = queryset.filter(
                Q(code__icontains=search)
                | Q(name__icontains=search)
                | Q(phone__icontains=search)
                | Q(province__icontains=search)
                | Q(city__icontains=search)
            )

        if "province" in filters:
            queryset = queryset.filter(
                province__iexact=filters["province"]
            )

        if "is_active" in filters:
            queryset = queryset.filter(
                is_active=filters["is_active"]
            )

        return Response(
            paginate(
                queryset,
                filters,
                lambda rows: CustomerResponseSerializer(
                    rows, many=True
                ).data,
            )
        )

    def post(self, request):

        data = self.validate_input(
            CustomerCreateSerializer,
            request.data,
        )

        customer = create_customer(
            user=request.user,
            **data,
        )

        return Response(
            CustomerResponseSerializer(customer).data,
            status=status.HTTP_201_CREATED,
        )


class CustomerDetailView(CustomerAPIView):

    permission_classes = [CanManageCustomers]

    def get(self, request, customer_id):

        customer_id = self.validate_id(customer_id)

        customer = get_object(
            customer_queryset(), customer_id
        )

        return Response(
            CustomerResponseSerializer(customer).data
        )

    def patch(self, request, customer_id):

        customer_id = self.validate_id(customer_id)

        data = self.validate_input(
            CustomerPatchSerializer,
            request.data,
        )

        customer = update_customer(
            user=request.user,
            customer_id=customer_id,
            **data,
        )

        return Response(
            CustomerResponseSerializer(customer).data
        )


class CustomerAccountListCreateView(CustomerAPIView):

    permission_classes = [CanManageCustomers]

    def get(self, request):

        filters = self.validate_query(
            CustomerAccountFilterSerializer,
            request,
        )

        queryset = customer_account_queryset()

        for field in (
            "customer_id",
            "currency_id",
            "is_active",
        ):
            if field in filters:
                queryset = queryset.filter(
                    **{field: filters[field]}
                )

        return Response(
            paginate(
                queryset,
                filters,
                lambda rows:
                    CustomerAccountResponseSerializer(
                        rows, many=True
                    ).data,
            )
        )

    def post(self, request):

        data = self.validate_input(
            CustomerAccountCreateSerializer,
            request.data,
        )

        account = create_customer_account(
            user=request.user,
            **data,
        )

        return Response(
            CustomerAccountResponseSerializer(
                account
            ).data,
            status=status.HTTP_201_CREATED,
        )


class CustomerAccountDetailView(CustomerAPIView):

    def get(self, request, account_id):

        account_id = self.validate_id(account_id)

        account = get_object(
            customer_account_queryset(), account_id
        )

        return Response(
            CustomerAccountResponseSerializer(
                account
            ).data
        )


class CustomerBalanceView(CustomerAPIView):

    def get(self, request, account_id):

        account_id = self.validate_id(account_id)

        filters = self.validate_query(
            CustomerBalanceFilterSerializer,
            request,
        )

        result = get_customer_account_balance(
            customer_account_id=account_id,
            as_of=filters.get("as_of"),
        )

        for field in (
            "receivable",
            "payable",
            "net_balance",
        ):
            result[field] = format(result[field], "f")

        return Response(result)


class CustomerStatementView(CustomerAPIView):

    def get(self, request, account_id):

        account_id = self.validate_id(account_id)

        mapping = get_object(
            customer_account_queryset(), account_id
        )

        filters = self.validate_query(
            CustomerStatementFilterSerializer,
            request,
        )

        queryset = get_ledger_lines(
            as_of=filters.get("date_to"),
        ).filter(
            account_id__in=[
                mapping.receivable_account_id,
                mapping.payable_account_id,
            ]
        ).select_related(
            "journal_entry",
            "account",
        ).order_by(
            "-journal_entry__entry_date",
            "-journal_entry_id",
            "-line_number",
            "-id",
        )

        if "date_from" in filters:
            queryset = queryset.filter(
                journal_entry__entry_date__gte=(
                    filters["date_from"]
                )
            )

        def serialize(rows):

            return [
                {
                    "id": line.pk,
                    "journal_id": line.journal_entry_id,
                    "journal_number":
                        line.journal_entry.entry_number,
                    "entry_date":
                        line.journal_entry.entry_date,
                    "source_type":
                        line.journal_entry.source_type,
                    "source_reference":
                        line.journal_entry.source_reference,
                    "journal_status":
                        line.journal_entry.status,
                    "account_code": line.account.code,
                    "account_type": (
                        "receivable"
                        if line.account_id ==
                        mapping.receivable_account_id
                        else "payable"
                    ),
                    "currency": mapping.currency.code,
                    "debit": format(line.debit, "f"),
                    "credit": format(line.credit, "f"),
                    "description": line.description,
                }
                for line in rows
            ]

        return Response(
            paginate(queryset, filters, serialize)
        )
