
from django.urls import path

from .views import (
    CSRFView,
    LoginView,
    LogoutView,
    CurrentUserView,
)



from .user_management_views import (
    ManagedUserListCreateView,
    ManagedUserDetailView,
    ManagedUserRoleView,
    ManagedUserStatusView,
)


from .password_management_views import (
    ManagedUserPasswordResetView,
    ChangeOwnPasswordView,
)

app_name = "accounts"


urlpatterns = [

    path(
        "users/<int:user_id>/reset-password/",
        ManagedUserPasswordResetView.as_view(),
        name="user-reset-password",
    ),

    path(
        "change-password/",
        ChangeOwnPasswordView.as_view(),
        name="change-password",
    ),


    path(
        "users/",
        ManagedUserListCreateView.as_view(),
        name="user-list-create",
    ),

    path(
        "users/<int:user_id>/",
        ManagedUserDetailView.as_view(),
        name="user-detail",
    ),

    path(
        "users/<int:user_id>/role/",
        ManagedUserRoleView.as_view(),
        name="user-role",
    ),

    path(
        "users/<int:user_id>/status/",
        ManagedUserStatusView.as_view(),
        name="user-status",
    ),

    path("csrf/", CSRFView.as_view(), name="csrf"),
    path("login/", LoginView.as_view(), name="login"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("me/", CurrentUserView.as_view(), name="me"),
]
