from pathlib import Path

from django.conf import settings
from django.http import HttpResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe


@never_cache
@require_safe
def frontend_index(request):
    """
    Serve the compiled React application.

    Financial API routes remain managed by Django.
    """
    index_path = Path(settings.FRONTEND_DIST_DIR) / "index.html"

    try:
        content = index_path.read_bytes()
    except (FileNotFoundError, IsADirectoryError):
        return HttpResponse(
            "ExchangeWise frontend is unavailable.",
            status=503,
            content_type="text/plain; charset=utf-8",
        )

    return HttpResponse(
        content,
        content_type="text/html; charset=utf-8",
    )


@never_cache
@require_safe
def deployment_health(request):
    """Non-sensitive startup readiness endpoint."""

    return HttpResponse(
        "OK",
        content_type="text/plain; charset=utf-8",
    )
