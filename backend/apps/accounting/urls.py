from apps.accounting.report_views import (
    TrialBalanceReportView,
    ProfitLossReportView,
    BalanceSheetReportView,
    DailyFinancialReportView,
)

from apps.accounting.ledger_views import AccountStatementView

from django.urls import path

from apps.accounting.views import (
    AccountListView,
    AccountDetailView,
    AccountBalanceView,
    AccountBalanceListView,
    JournalEntryListCreateView,
    JournalEntryDetailView,
    JournalEntryReversalView,
)


app_name = "accounting"


urlpatterns = [

    path(
        "reports/trial-balance/",
        TrialBalanceReportView.as_view(),
        name="report-trial-balance",
    ),

    path(
        "reports/profit-and-loss/",
        ProfitLossReportView.as_view(),
        name="report-profit-and-loss",
    ),

    path(
        "reports/balance-sheet/",
        BalanceSheetReportView.as_view(),
        name="report-balance-sheet",
    ),

    path(
        "reports/daily/",
        DailyFinancialReportView.as_view(),
        name="report-daily",
    ),


    path(
        "accounts/",
        AccountListView.as_view(),
        name="account-list",
    ),

    path(
        "accounts/<int:pk>/",
        AccountDetailView.as_view(),
        name="account-detail",
    ),

    path(
        "accounts/<int:pk>/balance/",
        AccountBalanceView.as_view(),
        name="account-balance",
    ),

    path(
        "accounts/<int:pk>/statement/",
        AccountStatementView.as_view(),
        name="account-statement",
    ),

    path(
        "balances/",
        AccountBalanceListView.as_view(),
        name="balance-list",
    ),

    path(
        "journals/",
        JournalEntryListCreateView.as_view(),
        name="journal-list-create",
    ),

    path(
        "journals/<int:pk>/",
        JournalEntryDetailView.as_view(),
        name="journal-detail",
    ),

    path(
        "journals/<int:pk>/reverse/",
        JournalEntryReversalView.as_view(),
        name="journal-reverse",
    ),

]
