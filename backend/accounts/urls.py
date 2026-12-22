from django.urls import path
from .views import (
    ChangePasswordView,
    CustomTokenRefreshView,
    LoginView,
    LogoutView,
    PasswordResetConfirmView,
    PasswordResetRequestView,
    ProfileView,
    RegisterView,
)

urlpatterns = [
    path("register/", RegisterView.as_view(), name="account-register"),
    path("login/", LoginView.as_view(), name="account-login"),
    path("logout/", LogoutView.as_view(), name="account-logout"),
    path("token/refresh/", CustomTokenRefreshView.as_view(), name="token-refresh"),
    path("profile/", ProfileView.as_view(), name="account-profile"),
    path("password/change/", ChangePasswordView.as_view(), name="account-password-change"),
    path("password/reset/", PasswordResetRequestView.as_view(), name="account-password-reset"),
    path("password/reset/confirm/", PasswordResetConfirmView.as_view(), name="account-password-reset-confirm"),
]
