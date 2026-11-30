
from django.contrib.auth import login, logout
from django.middleware.csrf import get_token
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.cache import never_cache

from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import LoginSerializer, UserSerializer
from .throttles import LoginRateThrottle


@method_decorator(never_cache, name="dispatch")
class CSRFView(APIView):

    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):

        return Response({
            "csrfToken": get_token(request._request),
        })


@method_decorator(never_cache, name="dispatch")
@method_decorator(csrf_protect, name="dispatch")
class LoginView(APIView):

    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [LoginRateThrottle]

    def post(self, request):

        serializer = LoginSerializer(
            data=request.data,
            context={"request": request._request},
        )

        serializer.is_valid(raise_exception=True)

        user = serializer.validated_data["user"]

        login(request._request, user)

        return Response(
            {
                "message": "Login successful.",
                "user": UserSerializer(user).data,
                "csrfToken": get_token(request._request),
            },
            status=status.HTTP_200_OK,
        )


@method_decorator(never_cache, name="dispatch")
class LogoutView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request):

        logout(request._request)

        return Response(
            {
                "message": "Logout successful.",
            },
            status=status.HTTP_200_OK,
        )


@method_decorator(never_cache, name="dispatch")
class CurrentUserView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        return Response(
            UserSerializer(request.user).data,
            status=status.HTTP_200_OK,
        )
