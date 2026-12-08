from django.urls import path

from . import views


app_name = "exchange"


urlpatterns = [

    path(
        "transactions/",
        views.ExchangeTransactionListCreateView.as_view(),
        name="transaction-list-create",
    ),

    path(
        "transactions/<int:transaction_id>/",
        views.ExchangeTransactionDetailView.as_view(),
        name="transaction-detail",
    ),

    path(
        "preview/",
        views.ExchangePreviewView.as_view(),
        name="preview",
    ),
]
