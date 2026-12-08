from django.contrib import admin
from django.urls import include, path


urlpatterns = [
    path("api/treasury/", include("apps.treasury.urls")),
    path("api/exchange/", include("apps.exchange.urls")),

    path("admin/", admin.site.urls),

    path(
        "api/auth/",
        include("apps.accounts.urls"),
    ),

    path(
        "api/currencies/",
        include("apps.currencies.urls"),
    ),

    path(
        "api/accounting/",
        include("apps.accounting.urls"),
    ),
]
