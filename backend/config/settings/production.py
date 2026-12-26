
from .base import *


DEBUG = False

MIDDLEWARE.insert(
    1,
    "whitenoise.middleware.WhiteNoiseMiddleware",
)

SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True

SECURE_CONTENT_TYPE_NOSNIFF = True

X_FRAME_OPTIONS = "DENY"


# Production React application
ROOT_URLCONF = "config.production_urls"

FRONTEND_DIST_DIR = ROOT_DIR / "frontend" / "dist"

STATICFILES_DIRS = [
    ("frontend", FRONTEND_DIST_DIR),
]
