from django.urls import path, re_path

from .frontend import deployment_health, frontend_index
from .urls import urlpatterns as backend_urlpatterns


urlpatterns = [
    *backend_urlpatterns,

    path(
        "_deployment/health/",
        deployment_health,
        name="deployment-health",
    ),

    path(
        "",
        frontend_index,
        name="frontend-index",
    ),

    re_path(
        r"^(?:login|exchange|remittances|treasury|partners|"
        r"customers|expenses|journal|reports|users|settings)/?$",
        frontend_index,
        name="frontend-page",
    ),
]
