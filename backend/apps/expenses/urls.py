from django.urls import path

from . import views


app_name = "expenses"


urlpatterns = [

    path(
        "categories/",
        views.CategoryListCreateView.as_view(),
        name="category-list-create",
    ),

    path(
        "categories/<int:category_id>/",
        views.CategoryDetailView.as_view(),
        name="category-detail",
    ),

    path(
        "transactions/",
        views.TransactionListCreateView.as_view(),
        name="transaction-list-create",
    ),

    path(
        "transactions/<int:transaction_id>/",
        views.TransactionDetailView.as_view(),
        name="transaction-detail",
    ),

    path(
        "transactions/<int:transaction_id>/reverse/",
        views.TransactionReverseView.as_view(),
        name="transaction-reverse",
    ),
]
