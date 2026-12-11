
from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction
from django.contrib.auth import get_user_model
from getpass import getpass


User = get_user_model()


class Command(BaseCommand):
    help = "Securely create a Platform Admin account"

    def handle(self, *args, **options):

        self.stdout.write(
            self.style.SUCCESS(
                "\n=== MediCare AI Platform Admin Setup ===\n"
            )
        )

        username = input("Enter username: ").strip()
        email = input("Enter real email address: ").strip().lower()

        if not username:
            raise CommandError("Username cannot be empty.")

        if not email:
            raise CommandError("Email cannot be empty.")

        from django.core.validators import validate_email

        try:
            validate_email(email)
        except ValidationError:
            raise CommandError("Please enter a valid email address.")

        if User.objects.filter(username=username).exists():
            raise CommandError("This username already exists.")

        if User.objects.filter(email__iexact=email).exists():
            raise CommandError("This email is already registered.")

        password = getpass("Enter password: ")
        confirm_password = getpass("Confirm password: ")

        if password != confirm_password:
            raise CommandError("Passwords do not match.")

        if not password:
            raise CommandError("Password cannot be empty.")

        temporary_user = User(
            username=username,
            email=email,
            role="platform_admin",
            pharmacy=None,
            is_active=True,
            is_staff=False,
            is_superuser=False,
        )

        try:
            validate_password(password, user=temporary_user)
        except ValidationError as error:
            raise CommandError("; ".join(error.messages))

        with transaction.atomic():
            temporary_user.set_password(password)
            temporary_user.save()

        self.stdout.write(
            self.style.SUCCESS(
                "\nPlatform Admin account created successfully!"
            )
        )

        self.stdout.write(f"Username: {username}")
        self.stdout.write(f"Email: {email}")
        self.stdout.write("Role: platform_admin")
        self.stdout.write("Pharmacy: None")
