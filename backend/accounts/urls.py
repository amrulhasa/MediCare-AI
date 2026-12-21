
from django.urls import path

from rest_framework_simplejwt.views import TokenRefreshView

from .views import (
    OwnerRegistrationView,
    StaffCreateView,
    StaffUpdateView,
    StaffStatusUpdateView,
    EmailVerificationView,
    VerifiedLoginView,
    PasswordResetRequestView,
    PasswordResetConfirmView,
    LogoutView,
    StaffResendVerificationView,
)
from .auth_serializers import SecureTokenRefreshSerializer


class SecureTokenRefreshView(TokenRefreshView):
    serializer_class = SecureTokenRefreshSerializer


urlpatterns = [
    path("register/", OwnerRegistrationView.as_view(), name="owner_register"),
    path("login/", VerifiedLoginView.as_view(), name="account_login"),
    path("logout/", LogoutView.as_view(), name="account_logout"),
    path("refresh/", SecureTokenRefreshView.as_view(), name="token_refresh"),

    path(
        "verify-email/<str:uidb64>/<str:token>/",
        EmailVerificationView.as_view(),
        name="verify_email",
    ),

    path("staff/", StaffCreateView.as_view(), name="staff_create"),
    path("staff/<int:pk>/", StaffUpdateView.as_view(), name="staff_update"),
    path(
        "staff/<int:pk>/status/",
        StaffStatusUpdateView.as_view(),
        name="staff_status_update",
    ),

    path(
        "password-reset/",
        PasswordResetRequestView.as_view(),
        name="password_reset_request",
    ),
    path(
        "password-reset/confirm/",
        PasswordResetConfirmView.as_view(),
        name="password_reset_confirm",
    ),
path(
    "staff/<int:pk>/resend-verification/",
    StaffResendVerificationView.as_view(),
    name="staff_resend_verification",
),
]