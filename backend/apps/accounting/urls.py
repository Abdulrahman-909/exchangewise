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
