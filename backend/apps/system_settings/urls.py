from django.urls import path

from apps.system_settings.views import SystemSettingsView


app_name = "system_settings"


urlpatterns = [

    path(
        "",
        SystemSettingsView.as_view(),
        name="configuration",
    ),
]
