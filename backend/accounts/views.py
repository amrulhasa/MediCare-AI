
from django.db import IntegrityError, transaction
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils.encoding import force_str
from django.utils.http import urlsafe_base64_decode

from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.exceptions import ValidationError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError

from .serializers import (
    OwnerRegistrationSerializer,
    StaffCreationSerializer,
)
from .permissions import IsPharmacyOwner
from .tokens import email_verification_token
from .emails import (
    send_email_verification,
    send_password_reset_email,
)
from .auth_serializers import (
    VerifiedTokenObtainPairSerializer,
    PasswordResetRequestSerializer,
    PasswordResetConfirmSerializer,
)

from pharmacy.permissions import ApprovedPharmacyPermission
from rest_framework.throttling import ScopedRateThrottle


User = get_user_model()


# ---------------------------------
# VERIFIED LOGIN
# ---------------------------------

class VerifiedLoginView(generics.GenericAPIView):

    serializer_class = VerifiedTokenObtainPairSerializer
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        return Response(
            serializer.validated_data,
            status=status.HTTP_200_OK,
        )

    # ---------------------------------
# SECURE LOGOUT
# ---------------------------------

class LogoutView(generics.GenericAPIView):

    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):

        refresh_token = request.data.get("refresh")

        if not refresh_token:
            return Response(
                {"detail": "Refresh token is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            token = RefreshToken(refresh_token)

            # Ensure the refresh token belongs to
            # the currently authenticated user.
            if str(token["user_id"]) != str(request.user.id):
                return Response(
                    {"detail": "Invalid refresh token."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # Blacklist the refresh token.
            token.blacklist()

        except TokenError:
            return Response(
                {"detail": "Invalid or already revoked refresh token."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            {"message": "Logout successful."},
            status=status.HTTP_200_OK,
        )
# ---------------------------------
# EMAIL VERIFICATION
# ---------------------------------

class EmailVerificationView(generics.GenericAPIView):

    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "email_verification"

    def get(self, request, uidb64, token):

        try:
            user_id = force_str(
                urlsafe_base64_decode(uidb64)
            )

            user = User.objects.get(pk=user_id)

        except (
            TypeError,
            ValueError,
            OverflowError,
            User.DoesNotExist,
        ):
            return Response(
                {"detail": "Invalid verification link."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if user.is_email_verified:
            return Response(
                {"message": "Email is already verified."},
                status=status.HTTP_200_OK,
            )

        if not email_verification_token.check_token(user, token):
            return Response(
                {
                    "detail": (
                        "Verification link is invalid or expired."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        user.is_email_verified = True

        user.save(
            update_fields=["is_email_verified"]
        )

        return Response(
            {"message": "Email verification successful."},
            status=status.HTTP_200_OK,
        )


# ---------------------------------
# PASSWORD RESET REQUEST
# ---------------------------------

class PasswordResetRequestView(generics.GenericAPIView):

    serializer_class = PasswordResetRequestSerializer
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "password_reset"

    def post(self, request, *args, **kwargs):

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data["email"]

        user = User.objects.filter(
            email__iexact=email,
            is_active=True,
            is_email_verified=True,
        ).first()

        if user:
            send_password_reset_email(user)

        return Response(
            {
                "message": (
                    "If an active, verified account exists "
                    "with this email, a password reset link "
                    "has been sent."
                )
            },
            status=status.HTTP_200_OK,
        )


# ---------------------------------
# PASSWORD RESET CONFIRMATION
# ---------------------------------

class PasswordResetConfirmView(generics.GenericAPIView):

    serializer_class = PasswordResetConfirmSerializer
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "password_reset_confirm"

    def post(self, request, *args, **kwargs):

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        uidb64 = serializer.validated_data["uidb64"]
        token = serializer.validated_data["token"]
        new_password = serializer.validated_data["new_password"]

        try:
            user_id = force_str(
                urlsafe_base64_decode(uidb64)
            )

            user = User.objects.get(
                pk=user_id,
                is_active=True,
                is_email_verified=True,
            )

        except (
            TypeError,
            ValueError,
            OverflowError,
            User.DoesNotExist,
        ):
            return Response(
                {"detail": "Invalid or expired password reset link."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not default_token_generator.check_token(user, token):
            return Response(
                {"detail": "Invalid or expired password reset link."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            validate_password(new_password, user)

        except DjangoValidationError as error:
            raise ValidationError({
                "new_password": error.messages
            })

        user.set_password(new_password)

        user.save(
            update_fields=["password"]
        )

        return Response(
            {
                "message": (
                    "Password reset successful. "
                    "You can now log in with your new password."
                )
            },
            status=status.HTTP_200_OK,
        )


# ---------------------------------
# OWNER REGISTRATION
# ---------------------------------

class OwnerRegistrationView(generics.CreateAPIView):

    serializer_class = OwnerRegistrationSerializer
    permission_classes = [AllowAny]

    def create(self, request, *args, **kwargs):

        serializer = self.get_serializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        try:
            with transaction.atomic():
                owner = serializer.save()

        except IntegrityError:
            return Response(
                {
                    "detail": (
                        "Registration conflict. This username, "
                        "user email, or pharmacy email may already exist. "
                        "Please review your information and try again."
                    )
                },
                status=status.HTTP_409_CONFLICT,
            )

        send_email_verification(owner)

        return Response(
            {
                "message": (
                    "Registration successful. Your pharmacy is "
                    "waiting for Platform Admin approval. "
                    "Please verify your email address."
                ),
                "owner": {
                    "id": owner.id,
                    "username": owner.username,
                    "email": owner.email,
                    "role": owner.role,
                    "pharmacy_id": owner.pharmacy_id,
                },
                "pharmacy": {
                    "id": owner.pharmacy.id,
                    "name": owner.pharmacy.name,
                    "status": owner.pharmacy.status,
                },
            },
            status=status.HTTP_201_CREATED,
        )


# ---------------------------------
# STAFF CREATION
# ---------------------------------

class StaffCreateView(generics.CreateAPIView):

    serializer_class = StaffCreationSerializer

    permission_classes = [
        IsAuthenticated,
        ApprovedPharmacyPermission,
        IsPharmacyOwner,
    ]

    def create(self, request, *args, **kwargs):

        serializer = self.get_serializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        try:
            with transaction.atomic():
                staff = serializer.save()

        except IntegrityError:
            return Response(
                {
                    "detail": (
                        "Staff creation conflict. This username or "
                        "email may already exist. Please review the "
                        "information and try again."
                    )
                },
                status=status.HTTP_409_CONFLICT,
            )

        send_email_verification(staff)

        return Response(
            serializer.data,
            status=status.HTTP_201_CREATED,
        )
