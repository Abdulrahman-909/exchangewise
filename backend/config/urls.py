from django.contrib import admin
from django.urls import include, path


urlpatterns = [

    path(
        "api/dashboard/",
        include("apps.dashboard.urls"),
    ),


    path(
        "api/settings/",
        include("apps.system_settings.urls"),
    ),

    path("api/expenses/", include("apps.expenses.urls")),
    path("api/treasury/", include("apps.treasury.urls")),
    path("api/exchange/", include("apps.exchange.urls")),
    path("api/partners/", include("apps.partners.urls")),
    path("api/remittances/", include("apps.remittances.urls")),
    path("api/customers/", include("apps.customers.urls")),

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
