
from django.conf import settings
from django.core.mail import send_mail
from django.contrib.auth.tokens import default_token_generator
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

from .tokens import email_verification_token


def send_email_verification(user):
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = email_verification_token.make_token(user)

    frontend_url = getattr(
        settings,
        "FRONTEND_URL",
        "http://localhost:5173",
    )

    verification_url = (
        f"{frontend_url}/verify-email/{uid}/{token}"
    )

    subject = "Verify your MediCare AI account"

    message = (
        f"Hello {user.first_name or user.username},\n\n"
        "Thank you for registering with MediCare AI.\n"
        "Please verify your email address by opening this link:\n\n"
        f"{verification_url}\n\n"
        "This verification link is time-limited and can only "
        "be used once.\n\n"
        "If you did not create this account, please ignore "
        "this email."
    )

    return send_mail(
        subject=subject,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=False,
    )


# ---------------------------------
# PASSWORD RESET EMAIL
# ---------------------------------

def send_password_reset_email(user):
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)

    frontend_url = getattr(
        settings,
        "FRONTEND_URL",
        "http://localhost:5173",
    )

    reset_url = (
        f"{frontend_url}/reset-password/{uid}/{token}"
    )

    subject = "Reset your MediCare AI password"

    message = (
        f"Hello {user.first_name or user.username},\n\n"
        "We received a request to reset your MediCare AI password.\n"
        "Open the following link to set a new password:\n\n"
        f"{reset_url}\n\n"
        "This password reset link expires after 24 hours "
        "and can only be used once.\n\n"
        "If you did not request a password reset, "
        "please ignore this email."
    )

    return send_mail(
        subject=subject,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=False,
    )
# ---------------------------------
# STAFF PASSWORD SETUP EMAIL
# ---------------------------------

def send_staff_password_setup_email(user):
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)

    frontend_url = getattr(
        settings,
        "FRONTEND_URL",
        "http://localhost:5173",
    )

    setup_url = (
        f"{frontend_url}/reset-password/{uid}/{token}"
    )

    subject = "Set Up Your MediCare AI Password"

    message = (
        f"Hello {user.first_name or user.username},\n\n"
        "Your email address has been verified successfully.\n"
        "Your MediCare AI staff account is almost ready.\n\n"
        "Please create your account password by opening "
        "the following link:\n\n"
        f"{setup_url}\n\n"
        "This link expires after 24 hours and can only "
        "be used once.\n\n"
        "If you did not expect this account, please ignore "
        "this email."
    )

    return send_mail(
        subject=subject,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=False,
    )
