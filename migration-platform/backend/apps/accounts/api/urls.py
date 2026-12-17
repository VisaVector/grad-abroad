from django.urls import path

from .auth_views import (
    ChangePasswordView,
    LoginView,
    LogoutView,
    RefreshView,
    RegisterView,
)
from .me_views import MeView
from .verification_views import (
    PasswordResetConfirmView,
    PasswordResetRequestView,
    ResendVerificationView,
    VerifyEmailView,
)

app_name = "accounts"

urlpatterns = [
    path("auth/register/", RegisterView.as_view(), name="register"),
    path("auth/login/", LoginView.as_view(), name="login"),
    path("auth/refresh/", RefreshView.as_view(), name="token-refresh"),
    path("auth/logout/", LogoutView.as_view(), name="logout"),
    path("auth/password/change/", ChangePasswordView.as_view(), name="password-change"),
    path("auth/password/reset/", PasswordResetRequestView.as_view(), name="password-reset"),
    path(
        "auth/password/reset/confirm/",
        PasswordResetConfirmView.as_view(),
        name="password-reset-confirm",
    ),
    path("auth/email/verify/", VerifyEmailView.as_view(), name="email-verify"),
    path("auth/email/resend/", ResendVerificationView.as_view(), name="email-resend"),
    path("me/", MeView.as_view(), name="me"),
]
