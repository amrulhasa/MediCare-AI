
import hmac

from django.contrib.auth import get_user_model

from rest_framework import serializers
from rest_framework.exceptions import AuthenticationFailed

from rest_framework_simplejwt.serializers import (
    TokenObtainPairSerializer,
    TokenRefreshSerializer,
)
from rest_framework_simplejwt.settings import api_settings
from rest_framework_simplejwt.utils import get_md5_hash_password


# ---------------------------------
# VERIFIED LOGIN SERIALIZER
# ---------------------------------

class VerifiedTokenObtainPairSerializer(TokenObtainPairSerializer):

    def validate(self, attrs):
        data = super().validate(attrs)

        if not self.user.is_email_verified:
            raise AuthenticationFailed(
                "Please verify your email address before logging in."
            )

        data["user"] = {
            "id": self.user.id,
            "username": self.user.username,
            "email": self.user.email,
            "role": self.user.role,
            "pharmacy_id": self.user.pharmacy_id,
        }

        return data


# ---------------------------------
# PASSWORD RESET REQUEST
# ---------------------------------

class PasswordResetRequestSerializer(serializers.Serializer):

    email = serializers.EmailField()


# ---------------------------------
# PASSWORD RESET CONFIRMATION
# ---------------------------------

class PasswordResetConfirmSerializer(serializers.Serializer):

    uidb64 = serializers.CharField()
    token = serializers.CharField()

    new_password = serializers.CharField(
        write_only=True,
        min_length=8,
    )

    confirm_password = serializers.CharField(
        write_only=True,
    )

    def validate(self, attrs):

        if attrs["new_password"] != attrs["confirm_password"]:
            raise serializers.ValidationError({
                "confirm_password": "Passwords do not match."
            })

        return attrs


# ---------------------------------
# SECURE REFRESH TOKEN SERIALIZER
# ---------------------------------

class SecureTokenRefreshSerializer(TokenRefreshSerializer):

    def validate(self, attrs):

        # Validate the Refresh Token first.
        # This also checks token validity and blacklist status.
        try:
            refresh = self.token_class(attrs["refresh"])
        except Exception:
            raise AuthenticationFailed(
                "Invalid or expired refresh token. Please log in again.",
                code="token_not_valid",
            )

        # Identify the user from the token.
        user_id = refresh.payload.get(
            api_settings.USER_ID_CLAIM
        )

        if user_id is None:
            raise AuthenticationFailed(
                "Invalid refresh token. Please log in again."
            )

        User = get_user_model()

        user = User.objects.filter(
            **{
                api_settings.USER_ID_FIELD: user_id
            }
        ).first()

        # Reject deleted or inactive accounts.
        if user is None or not user.is_active:
            raise AuthenticationFailed(
                "Your account is unavailable. Please log in again."
            )

        # Verify whether the user's password has changed.
        if api_settings.CHECK_REVOKE_TOKEN:

            token_password_hash = refresh.payload.get(
                api_settings.REVOKE_TOKEN_CLAIM
            )

            current_password_hash = get_md5_hash_password(
                user.password
            )

            if (
                not token_password_hash
                or not hmac.compare_digest(
                    token_password_hash,
                    current_password_hash,
                )
            ):
                raise AuthenticationFailed(
                    "Password has changed. Please log in again.",
                    code="password_changed",
                )

        # Handle refresh rotation and blacklisting
        # through SimpleJWT's built-in implementation.
        return super().validate(attrs)
