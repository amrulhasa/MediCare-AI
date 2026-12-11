
from django.urls import path

from rest_framework_simplejwt.views import TokenRefreshView

from .views import (
    OwnerRegistrationView,
    StaffCreateView,
    EmailVerificationView,
    VerifiedLoginView,
    PasswordResetRequestView,
    PasswordResetConfirmView,
)
from .views import (
    OwnerRegistrationView,
    StaffCreateView,
    EmailVerificationView,
    VerifiedLoginView,
    PasswordResetRequestView,
    PasswordResetConfirmView,
    LogoutView,
)

from .auth_serializers import SecureTokenRefreshSerializer


class SecureTokenRefreshView(TokenRefreshView):
    serializer_class = SecureTokenRefreshSerializer


urlpatterns = [
    # Owner Registration
    path(
        "register/",
        OwnerRegistrationView.as_view(),
        name="owner_register",
    ),

    # User Login
    path(
        "login/",
        VerifiedLoginView.as_view(),
        name="account_login",
    ),

    # Secure Logout
path(
    "logout/",
    LogoutView.as_view(),
    name="account_logout",
),

    # Refresh Access Token
    path(
        "refresh/",
        SecureTokenRefreshView.as_view(),
        name="token_refresh",
    ),

    # Email Verification
    path(
        "verify-email/<str:uidb64>/<str:token>/",
        EmailVerificationView.as_view(),
        name="verify_email",
    ),

    # Staff Account Creation
    path(
        "staff/",
        StaffCreateView.as_view(),
        name="staff_create",
    ),

    # Password Reset
    path(
        "password-reset/",
        PasswordResetRequestView.as_view(),
        name="password_reset_request",
    ),

    # Password Reset Confirmation
    path(
        "password-reset/confirm/",
        PasswordResetConfirmView.as_view(),
        name="password_reset_confirm",
    ),
]
