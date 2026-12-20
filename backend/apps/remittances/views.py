from decimal import Decimal

from django.core.paginator import Paginator, EmptyPage
from django.db.models import Q, Prefetch
from django.utils import timezone

from rest_framework import status
from rest_framework.exceptions import (
    APIException,
    NotFound,
    PermissionDenied,
    ValidationError,
)
from rest_framework.response import Response

from apps.partners.models import PartnerAccount
from apps.treasury.views import TreasuryAPIView

from .models import (
    Remittance,
    RemittancePayment,
    RemittanceEvent,
    CommissionRule,
)

from .permissions import (
    CanViewRemittances,
    CanManageRemittances,
)

from .serializers import (
    CommissionPreviewSerializer,
    RemittanceCreateSerializer,
    RemittancePayoutSerializer,
    RemittanceConfirmSerializer,
    RemittanceCancelSerializer,
    RemittanceFilterSerializer,
    RemittanceResponseSerializer,
    RemittanceDetailSerializer,
    CommissionRuleFilterSerializer,
    CommissionRuleCreateSerializer,
    CommissionRuleResponseSerializer,
    EmptySerializer,
)

from .services.exceptions import (
    RemittanceValidationError,
    RemittancePermissionError,
    RemittanceConflictError,
    RemittanceNotFoundError,
)

from .services.commissions import calculate_commission

from .services.transactions import (
    register_remittance,
    payout_remittance,
    confirm_outgoing_remittance,
    cancel_remittance,
)

from .services.rules import (
    create_commission_rule,
    deactivate_commission_rule,
)


class Conflict(APIException):

    status_code = status.HTTP_409_CONFLICT
    default_detail = "Remittance operation conflict."
    default_code = "conflict"


def remittance_queryset():

    return Remittance.objects.select_related(
        "partner",
        "partner_account",
        "currency",
        "created_by",
    ).order_by("-business_date", "-id")


def remittance_detail_queryset():

    return remittance_queryset().prefetch_related(
        Prefetch(
            "payments",
            queryset=RemittancePayment.objects.select_related(
                "journal_entry",
                "allocation_journal",
                "created_by",
            ),
        ),
        Prefetch(
            "events",
            queryset=RemittanceEvent.objects.select_related(
                "performed_by",
            ),
        ),
    )


def commission_rule_queryset():

    return CommissionRule.objects.select_related(
        "currency",
        "created_by",
    ).order_by(
        "currency_id",
        "direction",
        "minimum_amount",
        "id",
    )


def paginated_response(
    queryset,
    serializer_class,
    page_number,
    page_size,
):

    paginator = Paginator(queryset, page_size)

    try:

        page = paginator.page(page_number)

    except EmptyPage as exc:

        raise NotFound(
            "Requested page does not exist."
        ) from exc

    return Response({
        "count": paginator.count,
        "page": page.number,
        "page_size": page_size,
        "total_pages": paginator.num_pages,
        "has_next": page.has_next(),
        "has_previous": page.has_previous(),
        "results": serializer_class(
            page.object_list,
            many=True,
        ).data,
    })


class RemittanceAPIView(TreasuryAPIView):

    permission_classes = [CanViewRemittances]

    def handle_exception(self, exc):

        if isinstance(exc, RemittanceNotFoundError):

            exc = NotFound(str(exc))

        elif isinstance(exc, RemittancePermissionError):

            exc = PermissionDenied(str(exc))

        elif isinstance(exc, RemittanceConflictError):

            exc = Conflict(str(exc))

        elif isinstance(exc, RemittanceValidationError):

            exc = ValidationError({
                "detail": str(exc),
            })

        return super().handle_exception(exc)


class RemittanceListCreateView(RemittanceAPIView):

    permission_classes = [CanManageRemittances]

    def get(self, request):

        filters = self.validate_query(
            RemittanceFilterSerializer,
            request,
        )

        page_number = filters.pop("page")
        page_size = filters.pop("page_size")

        date_from = filters.pop("date_from", None)
        date_to = filters.pop("date_to", None)
        search = filters.pop("search", None)

        queryset = remittance_queryset().filter(
            **filters,
        )

        if date_from is not None:

            queryset = queryset.filter(
                business_date__gte=date_from,
            )

        if date_to is not None:

            queryset = queryset.filter(
                business_date__lte=date_to,
            )

        if search:

            condition = (
                Q(sender_name__icontains=search)
                | Q(receiver_name__icontains=search)
                | Q(external_reference__icontains=search)
                | Q(partner__name__icontains=search)
                | Q(partner__code__icontains=search)
            )

            if search.isascii() and search.isdigit():

                number = int(search)

                if 0 < number <= 9223372036854775807:

                    condition |= Q(number=number)

            queryset = queryset.filter(condition)

        return paginated_response(
            queryset,
            RemittanceResponseSerializer,
            page_number,
            page_size,
        )

    def post(self, request):

        data = self.validate_input(
            RemittanceCreateSerializer,
            request.data,
        )

        result = register_remittance(
            user=request.user,
            **data,
        )

        return Response(
            RemittanceDetailSerializer(result).data,
            status=status.HTTP_200_OK,
        )


class RemittanceDetailView(RemittanceAPIView):

    def get(self, request, remittance_id):

        remittance_id = self.validate_id(remittance_id)

        result = remittance_detail_queryset().filter(
            pk=remittance_id,
        ).first()

        if result is None:

            raise RemittanceNotFoundError(
                "Remittance does not exist."
            )

        return Response(
            RemittanceDetailSerializer(result).data,
        )


class RemittanceCommissionPreviewView(RemittanceAPIView):

    permission_classes = [CanManageRemittances]

    def post(self, request):

        data = self.validate_input(
            CommissionPreviewSerializer,
            request.data,
        )

        partner_account_id = data.pop(
            "partner_account_id",
        )

        mapping = PartnerAccount.objects.select_related(
            "partner",
            "currency",
        ).filter(
            pk=partner_account_id,
        ).first()

        if mapping is None:

            raise RemittanceNotFoundError(
                "Partner currency account does not exist."
            )

        if not mapping.partner.is_active or not mapping.is_active:

            raise RemittanceValidationError(
                "Partner and currency account must be active."
            )

        if not mapping.currency.is_active:

            raise RemittanceValidationError(
                "Currency is inactive."
            )

        calculation = calculate_commission(
            currency=mapping.currency,
            **data,
        )

        rule = calculation.pop("commission_rule")

        result = {
            key: format(value, "f")
            if isinstance(value, Decimal)
            else value
            for key, value in calculation.items()
        }

        return Response({
            "partner_account_id": mapping.pk,
            "partner_id": mapping.partner_id,
            "currency_id": mapping.currency_id,
            "currency_code": mapping.currency.code,
            "direction": data["direction"],
            "commission_rule_id": rule.pk if rule else None,
            **result,
            "calculated_at": timezone.now().isoformat(),
        })


class RemittancePayoutView(RemittanceAPIView):

    permission_classes = [CanManageRemittances]

    def post(self, request, remittance_id):

        remittance_id = self.validate_id(remittance_id)

        data = self.validate_input(
            RemittancePayoutSerializer,
            request.data,
        )

        result = payout_remittance(
            user=request.user,
            remittance_id=remittance_id,
            **data,
        )

        return Response(
            RemittanceDetailSerializer(result).data,
        )


class RemittanceConfirmView(RemittanceAPIView):

    permission_classes = [CanManageRemittances]

    def post(self, request, remittance_id):

        remittance_id = self.validate_id(remittance_id)

        data = self.validate_input(
            RemittanceConfirmSerializer,
            request.data,
        )

        result = confirm_outgoing_remittance(
            user=request.user,
            remittance_id=remittance_id,
            **data,
        )

        return Response(
            RemittanceDetailSerializer(result).data,
        )


class RemittanceCancelView(RemittanceAPIView):

    permission_classes = [CanManageRemittances]

    def post(self, request, remittance_id):

        remittance_id = self.validate_id(remittance_id)

        data = self.validate_input(
            RemittanceCancelSerializer,
            request.data,
        )

        result = cancel_remittance(
            user=request.user,
            remittance_id=remittance_id,
            **data,
        )

        return Response(
            RemittanceDetailSerializer(result).data,
        )


class CommissionRuleListCreateView(RemittanceAPIView):

    permission_classes = [CanManageRemittances]

    def get(self, request):

        filters = self.validate_query(
            CommissionRuleFilterSerializer,
            request,
        )

        page_number = filters.pop("page")
        page_size = filters.pop("page_size")

        if "is_active" not in request.query_params:

            filters.pop("is_active", None)

        queryset = commission_rule_queryset().filter(
            **filters,
        )

        return paginated_response(
            queryset,
            CommissionRuleResponseSerializer,
            page_number,
            page_size,
        )

    def post(self, request):

        data = self.validate_input(
            CommissionRuleCreateSerializer,
            request.data,
        )

        result = create_commission_rule(
            user=request.user,
            **data,
        )

        return Response(
            CommissionRuleResponseSerializer(result).data,
            status=status.HTTP_201_CREATED,
        )


class CommissionRuleDeactivateView(RemittanceAPIView):

    permission_classes = [CanManageRemittances]

    def post(self, request, rule_id):

        rule_id = self.validate_id(rule_id)

        self.validate_input(
            EmptySerializer,
            request.data,
        )

        result = deactivate_commission_rule(
            user=request.user,
            rule_id=rule_id,
        )

        return Response(
            CommissionRuleResponseSerializer(result).data,
        )
