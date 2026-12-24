
from rest_framework.throttling import SimpleRateThrottle, UserRateThrottle


class LoginRateThrottle(SimpleRateThrottle):

    scope = "login"
    rate = "5/min"

    def get_cache_key(self, request, view):

        ident = request.META.get("REMOTE_ADDR") or "unknown"

        return self.cache_format % {
            "scope": self.scope,
            "ident": ident,
        }


class PasswordChangeThrottle(UserRateThrottle):

    scope = "password_change"

    rate = "5/min"


class PasswordResetThrottle(UserRateThrottle):

    scope = "password_reset"

    rate = "10/min"
