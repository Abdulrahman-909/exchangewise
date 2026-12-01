
from django.urls import path

from .views import (
    CurrencyListView,
    ExchangeRateListCreateView,
    CurrentExchangeRateListView,
    ExchangeRateDetailView,
)


app_name = "currencies"


urlpatterns = [
    path(
        "",
        CurrencyListView.as_view(),
        name="currency-list",
    ),
    path(
        "rates/",
        ExchangeRateListCreateView.as_view(),
        name="rate-list-create",
    ),
    path(
        "rates/current/",
        CurrentExchangeRateListView.as_view(),
        name="rate-current",
    ),
    path(
        "rates/<int:pk>/",
        ExchangeRateDetailView.as_view(),
        name="rate-detail",
    ),
]
