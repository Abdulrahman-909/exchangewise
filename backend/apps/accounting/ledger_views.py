from django.db import DatabaseError

from rest_framework import status

from rest_framework.response import Response

from rest_framework.views import APIView

from apps.accounts.permissions import (
    CanManageAccounting,
)

from apps.accounting.services.ledger import (
    get_account_statement,
)

from apps.accounting.services.exceptions import (
    AccountNotFoundError,
    InvalidAccountError,
    InvalidJournalEntryError,
)

from apps.accounting.ledger_serializers import (
    LedgerStatementQuerySerializer,
    LedgerStatementSerializer,
)

from apps.accounting.views import (
    database_error_response,
)


class AccountStatementView(APIView):

    permission_classes = (
        CanManageAccounting,
    )

    def get(self, request, pk):

        query = LedgerStatementQuerySerializer(
            data=request.query_params,
        )

        query.is_valid(
            raise_exception=True,
        )

        try:

            statement = get_account_statement(

                account_id=pk,

                **query.validated_data,
            )

        except AccountNotFoundError:

            return Response(

                {
                    "detail": "Account not found.",
                },

                status=status.HTTP_404_NOT_FOUND,
            )

        except (
            InvalidAccountError,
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

        serializer = LedgerStatementSerializer(

            statement,
        )

        return Response(

            serializer.data,

            status=status.HTTP_200_OK,
        )
