from django.db import DatabaseError

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .api_errors import (
    treasury_error_response,
    database_error_response,
)

from .permissions import (
    CanViewTreasury,
    CanManageTreasury,
)

from .serializers import (
    CashRegisterCreateSerializer,
    CashRegisterUpdateSerializer,
    CashRegisterFilterSerializer,
    RegisterAccountCreateSerializer,
    RegisterAccountFilterSerializer,
    PositiveIDField,
)

from .response_serializers import (
    CashRegisterResponseSerializer,
    CashRegisterAccountResponseSerializer,
)

from .services.exceptions import TreasuryError

from .services.registers import (
    create_cash_register,
    get_cash_register,
    list_cash_registers,
    update_cash_register,
)

from .services.register_accounts import (
    create_register_account,
    get_register_account,
    list_register_accounts,
)


class TreasuryAPIView(APIView):

    permission_classes = [CanViewTreasury]

    def handle_exception(self, exc):

        if isinstance(exc, TreasuryError):

            return treasury_error_response(exc)

        if isinstance(exc, DatabaseError):

            return database_error_response(exc)

        return super().handle_exception(exc)

    @staticmethod
    def validate_input(serializer_class, data):

        serializer = serializer_class(data=data)

        serializer.is_valid(raise_exception=True)

        return serializer.validated_data

    @staticmethod
    def validate_query(serializer_class, request):

        from rest_framework.exceptions import ValidationError

        query = request.query_params

        repeated = [
            key
            for key in query
            if len(query.getlist(key)) != 1
        ]

        if repeated:

            raise ValidationError({
                key: ["Repeated query parameter."]
                for key in repeated
            })

        return TreasuryAPIView.validate_input(
            serializer_class,
            query.dict(),
        )

    @staticmethod
    def validate_id(value):

        return PositiveIDField().run_validation(value)


# Cash registers


class CashRegisterListCreateView(TreasuryAPIView):

    permission_classes = [CanManageTreasury]

    def get(self, request):

        filters = self.validate_query(
            CashRegisterFilterSerializer,
            request,
        )

        registers = list_cash_registers(
            user=request.user,
            **filters,
        )

        serializer = CashRegisterResponseSerializer(
            registers,
            many=True,
        )

        return Response(serializer.data)

    def post(self, request):

        data = self.validate_input(
            CashRegisterCreateSerializer,
            request.data,
        )

        register = create_cash_register(
            user=request.user,
            **data,
        )

        serializer = CashRegisterResponseSerializer(
            register,
        )

        return Response(
            serializer.data,
            status=status.HTTP_201_CREATED,
        )


class CashRegisterDetailView(TreasuryAPIView):

    permission_classes = [CanManageTreasury]

    def get(self, request, register_id):

        register_id = self.validate_id(register_id)

        register = get_cash_register(
            user=request.user,
            register_id=register_id,
        )

        return Response(
            CashRegisterResponseSerializer(register).data
        )

    def patch(self, request, register_id):

        register_id = self.validate_id(register_id)

        data = self.validate_input(
            CashRegisterUpdateSerializer,
            request.data,
        )

        register = update_cash_register(
            user=request.user,
            register_id=register_id,
            **data,
        )

        return Response(
            CashRegisterResponseSerializer(register).data
        )


# Register currency accounts


class RegisterAccountListCreateView(TreasuryAPIView):

    permission_classes = [CanManageTreasury]

    def get(self, request):

        filters = self.validate_query(
            RegisterAccountFilterSerializer,
            request,
        )

        accounts = list_register_accounts(
            user=request.user,
            **filters,
        )

        serializer = CashRegisterAccountResponseSerializer(
            accounts,
            many=True,
        )

        return Response(serializer.data)

    def post(self, request):

        data = self.validate_input(
            RegisterAccountCreateSerializer,
            request.data,
        )

        account = create_register_account(
            user=request.user,
            **data,
        )

        serializer = CashRegisterAccountResponseSerializer(
            account,
        )

        return Response(
            serializer.data,
            status=status.HTTP_201_CREATED,
        )


class RegisterAccountDetailView(TreasuryAPIView):

    permission_classes = [CanViewTreasury]

    def get(self, request, register_account_id):

        register_account_id = self.validate_id(
            register_account_id,
        )

        account = get_register_account(
            user=request.user,
            register_account_id=register_account_id,
        )

        return Response(
            CashRegisterAccountResponseSerializer(account).data
        )

# Cash session and count dependencies

from .permissions import CanOperateTreasury

from .serializers import (
    CashSessionOpenSerializer,
    CashSessionCloseSerializer,
    CashSessionFilterSerializer,
    CashCountCreateSerializer,
    CashCountFilterSerializer,
)

from .response_serializers import (
    CashSessionResponseSerializer,
    CashCountResponseSerializer,
)

from .services.sessions import (
    open_cash_session,
    close_cash_session,
    get_cash_session,
    list_cash_sessions,
)

from .services.counts import (
    record_opening_count,
    record_closing_count,
    get_cash_count,
    list_cash_counts,
    build_cash_count_result,
)


# Cash sessions


class CashSessionListView(TreasuryAPIView):

    def get(self, request):

        filters = self.validate_query(
            CashSessionFilterSerializer,
            request,
        )

        sessions = list_cash_sessions(
            user=request.user,
            **filters,
        )

        return Response(
            CashSessionResponseSerializer(
                sessions,
                many=True,
            ).data
        )


class CashSessionDetailView(TreasuryAPIView):

    def get(self, request, session_id):

        session_id = self.validate_id(session_id)

        session = get_cash_session(
            user=request.user,
            session_id=session_id,
        )

        return Response(
            CashSessionResponseSerializer(session).data
        )


class CashSessionOpenView(TreasuryAPIView):

    permission_classes = [CanOperateTreasury]

    def post(self, request):

        data = self.validate_input(
            CashSessionOpenSerializer,
            request.data,
        )

        session = open_cash_session(
            user=request.user,
            **data,
        )

        return Response(
            CashSessionResponseSerializer(session).data,
            status=status.HTTP_201_CREATED,
        )


class CashSessionCloseView(TreasuryAPIView):

    permission_classes = [CanOperateTreasury]

    def post(self, request, session_id):

        session_id = self.validate_id(session_id)

        data = self.validate_input(
            CashSessionCloseSerializer,
            request.data,
        )

        session = close_cash_session(
            user=request.user,
            session_id=session_id,
            **data,
        )

        return Response(
            CashSessionResponseSerializer(session).data,
            status=status.HTTP_200_OK,
        )


# Cash counts


class CashCountListView(TreasuryAPIView):

    def get(self, request):

        filters = self.validate_query(
            CashCountFilterSerializer,
            request,
        )

        counts = list_cash_counts(
            user=request.user,
            **filters,
        )

        return Response(
            CashCountResponseSerializer(
                counts,
                many=True,
            ).data
        )


class CashCountDetailView(TreasuryAPIView):

    def get(self, request, count_id):

        count_id = self.validate_id(count_id)

        count = get_cash_count(
            user=request.user,
            count_id=count_id,
        )

        return Response(
            CashCountResponseSerializer(count).data
        )


class CashOpeningCountView(TreasuryAPIView):

    permission_classes = [CanOperateTreasury]

    def post(self, request):

        data = self.validate_input(
            CashCountCreateSerializer,
            request.data,
        )

        count = record_opening_count(
            user=request.user,
            **data,
        )

        result = build_cash_count_result(
            count=count,
        )

        return Response(
            CashCountResponseSerializer(result).data,
            status=status.HTTP_201_CREATED,
        )


class CashClosingCountView(TreasuryAPIView):

    permission_classes = [CanOperateTreasury]

    def post(self, request):

        data = self.validate_input(
            CashCountCreateSerializer,
            request.data,
        )

        count = record_closing_count(
            user=request.user,
            **data,
        )

        result = build_cash_count_result(
            count=count,
        )

        return Response(
            CashCountResponseSerializer(result).data,
            status=status.HTTP_201_CREATED,
        )

# Cash movement and balance dependencies

from .permissions import CanMoveTreasuryCash

from .serializers import (
    CashInSerializer,
    CashOutSerializer,
    CashTransferSerializer,
    RegisterBalanceFilterSerializer,
    AllRegisterBalancesFilterSerializer,
    RegisterAccountBalanceFilterSerializer,
    SessionBalanceFilterSerializer,
)

from .response_serializers import (
    CashTransactionResponseSerializer,
    RegisterBalanceResponseSerializer,
    SessionBalanceResponseSerializer,
)

from .services.transactions import (
    cash_in,
    cash_out,
    cash_transfer,
)

from .services.balances import (
    get_register_account_balance,
    get_register_balances,
    get_all_register_balances,
    get_session_balance,
)


# Cash movements


class CashInView(TreasuryAPIView):

    permission_classes = [CanMoveTreasuryCash]

    def post(self, request):

        data = self.validate_input(
            CashInSerializer,
            request.data,
        )

        movement = cash_in(
            user=request.user,
            **data,
        )

        return Response(
            CashTransactionResponseSerializer(
                movement,
            ).data,
            status=status.HTTP_200_OK,
        )


class CashOutView(TreasuryAPIView):

    permission_classes = [CanMoveTreasuryCash]

    def post(self, request):

        data = self.validate_input(
            CashOutSerializer,
            request.data,
        )

        movement = cash_out(
            user=request.user,
            **data,
        )

        return Response(
            CashTransactionResponseSerializer(
                movement,
            ).data,
            status=status.HTTP_200_OK,
        )


class CashTransferView(TreasuryAPIView):

    permission_classes = [CanMoveTreasuryCash]

    def post(self, request):

        data = self.validate_input(
            CashTransferSerializer,
            request.data,
        )

        movement = cash_transfer(
            user=request.user,
            **data,
        )

        return Response(
            CashTransactionResponseSerializer(
                movement,
            ).data,
            status=status.HTTP_200_OK,
        )


# Treasury balances


class AllRegisterBalancesView(TreasuryAPIView):

    def get(self, request):

        filters = self.validate_query(
            AllRegisterBalancesFilterSerializer,
            request,
        )

        balances = get_all_register_balances(
            user=request.user,
            **filters,
        )

        return Response(
            RegisterBalanceResponseSerializer(
                balances,
                many=True,
            ).data
        )


class RegisterBalancesView(TreasuryAPIView):

    def get(self, request, register_id):

        register_id = self.validate_id(register_id)

        filters = self.validate_query(
            RegisterBalanceFilterSerializer,
            request,
        )

        balances = get_register_balances(
            user=request.user,
            register_id=register_id,
            **filters,
        )

        return Response(
            RegisterBalanceResponseSerializer(
                balances,
                many=True,
            ).data
        )


class RegisterAccountBalanceView(TreasuryAPIView):

    def get(self, request, register_account_id):

        register_account_id = self.validate_id(
            register_account_id,
        )

        filters = self.validate_query(
            RegisterAccountBalanceFilterSerializer,
            request,
        )

        balance = get_register_account_balance(
            user=request.user,
            register_account_id=register_account_id,
            **filters,
        )

        return Response(
            RegisterBalanceResponseSerializer(
                balance,
            ).data
        )


class SessionBalanceView(TreasuryAPIView):

    def get(self, request, session_id):

        session_id = self.validate_id(session_id)

        filters = self.validate_query(
            SessionBalanceFilterSerializer,
            request,
        )

        balance = get_session_balance(
            user=request.user,
            session_id=session_id,
            **filters,
        )

        return Response(
            SessionBalanceResponseSerializer(
                balance,
            ).data
        )

# Transaction history dependencies

from django.core.paginator import (
    Paginator,
    EmptyPage,
)

from rest_framework.exceptions import NotFound

from .serializers import CashTransactionFilterSerializer

from .services.transactions import (
    get_cash_transaction,
    list_cash_transactions,
)


class CashTransactionListView(TreasuryAPIView):

    def get(self, request):

        filters = self.validate_query(
            CashTransactionFilterSerializer,
            request,
        )

        page_number = filters.pop("page")
        page_size = filters.pop("page_size")

        queryset = list_cash_transactions(
            user=request.user,
            **filters,
        )

        paginator = Paginator(
            queryset,
            page_size,
        )

        try:

            page = paginator.page(page_number)

        except EmptyPage as exc:

            raise NotFound(
                "Transaction history page does not exist."
            ) from exc

        serializer = CashTransactionResponseSerializer(
            page.object_list,
            many=True,
        )

        return Response({
            "count": paginator.count,
            "page": page.number,
            "page_size": page_size,
            "total_pages": paginator.num_pages,
            "has_next": page.has_next(),
            "has_previous": page.has_previous(),
            "results": serializer.data,
        })


class CashTransactionDetailView(TreasuryAPIView):

    def get(self, request, transaction_id):

        transaction_id = self.validate_id(
            transaction_id,
        )

        movement = get_cash_transaction(
            user=request.user,
            transaction_id=transaction_id,
        )

        return Response(
            CashTransactionResponseSerializer(
                movement,
            ).data
        )
