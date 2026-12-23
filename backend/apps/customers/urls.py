from django.urls import path

from .views import (
    CustomerListCreateView,
    CustomerDetailView,
    CustomerAccountListCreateView,
    CustomerAccountDetailView,
    CustomerBalanceView,
    CustomerStatementView,
)


from .transaction_views import (
    CustomerTransactionListCreateView,
    CustomerTransactionDetailView,
    CustomerTransactionReverseView,
)


app_name = "customers"

urlpatterns = [
    path(
        "transactions/",
        CustomerTransactionListCreateView.as_view(),
        name="transaction-list",
    ),
    path(
        "transactions/<int:transaction_id>/",
        CustomerTransactionDetailView.as_view(),
        name="transaction-detail",
    ),
    path(
        "transactions/<int:transaction_id>/reverse/",
        CustomerTransactionReverseView.as_view(),
        name="transaction-reverse",
    ),
    path(
        "",
        CustomerListCreateView.as_view(),
        name="customer-list",
    ),
    path(
        "<int:customer_id>/",
        CustomerDetailView.as_view(),
        name="customer-detail",
    ),
    path(
        "accounts/",
        CustomerAccountListCreateView.as_view(),
        name="account-list",
    ),
    path(
        "accounts/<int:account_id>/",
        CustomerAccountDetailView.as_view(),
        name="account-detail",
    ),
    path(
        "accounts/<int:account_id>/balance/",
        CustomerBalanceView.as_view(),
        name="account-balance",
    ),
    path(
        "accounts/<int:account_id>/statement/",
        CustomerStatementView.as_view(),
        name="account-statement",
    ),
]
