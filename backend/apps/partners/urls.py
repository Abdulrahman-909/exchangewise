from django.urls import path

from .views import (
    PartnerListCreateView,
    PartnerDetailView,
    PartnerAccountListCreateView,
    PartnerAccountDetailView,
    PartnerBalanceView,
    PartnerStatementView,
)


app_name = "partners"

urlpatterns = [
    path(
        "",
        PartnerListCreateView.as_view(),
        name="partner-list",
    ),
    path(
        "<int:partner_id>/",
        PartnerDetailView.as_view(),
        name="partner-detail",
    ),
    path(
        "accounts/",
        PartnerAccountListCreateView.as_view(),
        name="account-list",
    ),
    path(
        "accounts/<int:account_id>/",
        PartnerAccountDetailView.as_view(),
        name="account-detail",
    ),
    path(
        "accounts/<int:account_id>/balance/",
        PartnerBalanceView.as_view(),
        name="account-balance",
    ),
    path(
        "accounts/<int:account_id>/statement/",
        PartnerStatementView.as_view(),
        name="account-statement",
    ),
]
