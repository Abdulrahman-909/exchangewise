from django.db import transaction
from django.urls import path

from .views import DashboardView


app_name = "dashboard"


urlpatterns = [

    path(
        "",
        transaction.non_atomic_requests(
            DashboardView.as_view(),
        ),
        name="summary",
    ),
]
