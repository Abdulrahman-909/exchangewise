from django.urls import path

from . import views


app_name = "treasury"


urlpatterns = [

    # Cash registers

    path(
        "registers/",
        views.CashRegisterListCreateView.as_view(),
        name="register-list-create",
    ),
    path(
        "registers/<int:register_id>/",
        views.CashRegisterDetailView.as_view(),
        name="register-detail",
    ),
    path(
        "registers/<int:register_id>/balances/",
        views.RegisterBalancesView.as_view(),
        name="register-balances",
    ),

    # Register currency accounts

    path(
        "register-accounts/",
        views.RegisterAccountListCreateView.as_view(),
        name="register-account-list-create",
    ),
    path(
        "register-accounts/<int:register_account_id>/",
        views.RegisterAccountDetailView.as_view(),
        name="register-account-detail",
    ),
    path(
        "register-accounts/<int:register_account_id>/balance/",
        views.RegisterAccountBalanceView.as_view(),
        name="register-account-balance",
    ),

    # Cash sessions

    path(
        "sessions/",
        views.CashSessionListView.as_view(),
        name="session-list",
    ),
    path(
        "sessions/open/",
        views.CashSessionOpenView.as_view(),
        name="session-open",
    ),
    path(
        "sessions/<int:session_id>/",
        views.CashSessionDetailView.as_view(),
        name="session-detail",
    ),
    path(
        "sessions/<int:session_id>/close/",
        views.CashSessionCloseView.as_view(),
        name="session-close",
    ),
    path(
        "sessions/<int:session_id>/balance/",
        views.SessionBalanceView.as_view(),
        name="session-balance",
    ),

    # Cash counts

    path(
        "counts/",
        views.CashCountListView.as_view(),
        name="count-list",
    ),
    path(
        "counts/opening/",
        views.CashOpeningCountView.as_view(),
        name="count-opening",
    ),
    path(
        "counts/closing/",
        views.CashClosingCountView.as_view(),
        name="count-closing",
    ),
    path(
        "counts/<int:count_id>/",
        views.CashCountDetailView.as_view(),
        name="count-detail",
    ),

    # Cash transactions

    path(
        "transactions/",
        views.CashTransactionListView.as_view(),
        name="transaction-list",
    ),
    path(
        "transactions/cash-in/",
        views.CashInView.as_view(),
        name="cash-in",
    ),
    path(
        "transactions/cash-out/",
        views.CashOutView.as_view(),
        name="cash-out",
    ),
    path(
        "transactions/transfer/",
        views.CashTransferView.as_view(),
        name="cash-transfer",
    ),
    path(
        "transactions/<int:transaction_id>/",
        views.CashTransactionDetailView.as_view(),
        name="transaction-detail",
    ),

    # Treasury balances

    path(
        "balances/",
        views.AllRegisterBalancesView.as_view(),
        name="all-balances",
    ),
]
