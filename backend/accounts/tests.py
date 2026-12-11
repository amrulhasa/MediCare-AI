
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator  # pyright: ignore[reportMissingModuleSource]
from django.test import TestCase, override_settings
from django.urls import reverse
from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError
from django.utils.http import urlsafe_base64_encode
from django.utils.encoding import force_bytes

from rest_framework.test import (
    APIClient,
    APIRequestFactory,
    force_authenticate,
)
from rest_framework.views import APIView

from pharmacy.models import Pharmacy
from pharmacy.permissions import ApprovedPharmacyPermission

from accounts.tokens import email_verification_token
from django.core import mail
from django.core.cache import cache


User = get_user_model()


class AccountIntegrationTests(TestCase):

    def setUp(self):
        cache.clear()

        self.client = APIClient()
        self.register_url = reverse("owner_register")
        self.login_url = reverse("account_login")
        self.staff_url = reverse("staff_create")

        self.pharmacy = Pharmacy.objects.create(
            name="Approved Test Pharmacy",
            owner_name="Test Owner",
            email="approved@example.com",
            phone="01711111111",
            address="Dhaka",
            status="approved",
            is_verified=True,
            is_active=True,
        )

        self.owner = User.objects.create_user(
            username="test_owner",
            email="owner@example.com",
            password="TestPass123!",
            role="pharmacy_owner",
            pharmacy=self.pharmacy,
        )

        self.manager = User.objects.create_user(
            username="test_manager",
            email="manager@example.com",
            password="TestPass123!",
            role="manager",
            pharmacy=self.pharmacy,
        )

        self.platform_admin = User.objects.create_user(
            username="test_platform_admin",
            email="admin@example.com",
            password="TestPass123!",
            role="platform_admin",
            pharmacy=None,
        )

            # ---------------------------------
    # REGISTRATION EMAIL TESTS
    # ---------------------------------

    @patch("accounts.views.send_email_verification")
    def test_owner_registration_sends_verification_email(
        self,
        mock_send_email,
    ):
        response = self.client.post(
            self.register_url,
            self.registration_data(),
            format="json",
        )

        self.assertEqual(response.status_code, 201)

        owner = User.objects.get(username="new_owner")

        mock_send_email.assert_called_once_with(owner)

        self.assertFalse(owner.is_email_verified)

    @patch("accounts.views.send_email_verification")
    def test_staff_creation_sends_verification_email(
        self,
        mock_send_email,
    ):
        self.client.force_authenticate(user=self.owner)

        response = self.client.post(
            self.staff_url,
            {
                "username": "email_test_staff",
                "email": "emailstaff@example.com",
                "password": "StaffPass123!",
                "confirm_password": "StaffPass123!",
                "first_name": "Email",
                "last_name": "Test",
                "phone": "01611111112",
                "role": "pharmacist",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)

        staff = User.objects.get(username="email_test_staff")

        mock_send_email.assert_called_once_with(staff)

        self.assertFalse(staff.is_email_verified)

    def registration_data(self):
        return {
            "username": "new_owner",
            "email": "newowner@example.com",
            "password": "StrongPass123!",
            "confirm_password": "StrongPass123!",
            "owner_name": "New Pharmacy Owner",
            "phone": "01911111111",
            "pharmacy_name": "New Test Pharmacy",
            "pharmacy_email": "newpharmacy@example.com",
            "pharmacy_phone": "01922222222",
            "pharmacy_address": "Dhaka, Bangladesh",
        }

    # ---------------------------------
    # OWNER REGISTRATION
    # ---------------------------------

    def test_owner_registration_success(self):
        response = self.client.post(
            self.register_url,
            self.registration_data(),
            format="json",
        )

        self.assertEqual(response.status_code, 201)

        owner = User.objects.get(username="new_owner")
        pharmacy = owner.pharmacy

        self.assertEqual(owner.role, "pharmacy_owner")
        self.assertEqual(owner.pharmacy_id, pharmacy.id)

        self.assertEqual(pharmacy.status, "pending")
        self.assertFalse(pharmacy.is_verified)
        self.assertTrue(pharmacy.is_active)

        self.assertNotEqual(owner.password, "StrongPass123!")
        self.assertTrue(owner.check_password("StrongPass123!"))

    def test_public_registration_cannot_create_platform_admin(self):
        data = self.registration_data()
        data["role"] = "platform_admin"

        response = self.client.post(
            self.register_url,
            data,
            format="json",
        )

        self.assertEqual(response.status_code, 201)

        owner = User.objects.get(username="new_owner")
        self.assertEqual(owner.role, "pharmacy_owner")

    def test_registration_rejects_password_mismatch(self):
        data = self.registration_data()
        data["confirm_password"] = "DifferentPass123!"

        response = self.client.post(
            self.register_url,
            data,
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertFalse(
            User.objects.filter(username="new_owner").exists()
        )

    def test_registration_rejects_duplicate_username(self):
        data = self.registration_data()
        data["username"] = self.owner.username

        response = self.client.post(
            self.register_url,
            data,
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_registration_rejects_duplicate_owner_email(self):
        data = self.registration_data()
        data["email"] = self.owner.email

        response = self.client.post(
            self.register_url,
            data,
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_registration_rejects_duplicate_pharmacy_email(self):
        data = self.registration_data()
        data["pharmacy_email"] = self.pharmacy.email

        response = self.client.post(
            self.register_url,
            data,
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    # ---------------------------------
    # JWT LOGIN
    # ---------------------------------

    def test_registered_pending_owner_can_login(self):
        response = self.client.post(
            self.register_url,
            self.registration_data(),
            format="json",
        )

        self.assertEqual(response.status_code, 201)

        owner = User.objects.get(username="new_owner")
        owner.is_email_verified = True
        owner.save(update_fields=["is_email_verified"])

        login_response = self.client.post(
            self.login_url,
            {
                "username": "new_owner",
                "password": "StrongPass123!",
            },
            format="json",
        )

        self.assertEqual(login_response.status_code, 200)
        self.assertIn("access", login_response.data)
        self.assertIn("refresh", login_response.data)

    def test_unverified_owner_cannot_login(self):
        registration_response = self.client.post(
            self.register_url,
            self.registration_data(),
            format="json",
        )

        self.assertEqual(registration_response.status_code, 201)

        login_response = self.client.post(
            self.login_url,
            {
                "username": "new_owner",
                "password": "StrongPass123!",
            },
            format="json",
        )

        self.assertEqual(login_response.status_code, 401)
        self.assertNotIn("access", login_response.data)
        self.assertNotIn("refresh", login_response.data)

    def test_login_rejects_wrong_password(self):
        response = self.client.post(
            self.login_url,
            {
                "username": self.owner.username,
                "password": "WrongPassword123!",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 401)

    # ---------------------------------
    # STAFF CREATION
    # ---------------------------------

    def test_owner_can_create_staff(self):
        self.client.force_authenticate(user=self.owner)

        response = self.client.post(
            self.staff_url,
            {
                "username": "new_pharmacist",
                "email": "pharmacist@example.com",
                "password": "StaffPass123!",
                "confirm_password": "StaffPass123!",
                "first_name": "New",
                "last_name": "Pharmacist",
                "phone": "01611111111",
                "role": "pharmacist",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)

        staff = User.objects.get(username="new_pharmacist")

        self.assertEqual(staff.role, "pharmacist")
        self.assertEqual(staff.pharmacy_id, self.pharmacy.id)
        self.assertTrue(staff.check_password("StaffPass123!"))

    def test_manager_cannot_create_staff(self):
        self.client.force_authenticate(user=self.manager)

        response = self.client.post(
            self.staff_url,
            {
                "username": "unauthorized_staff",
                "email": "unauthorized@example.com",
                "password": "StaffPass123!",
                "confirm_password": "StaffPass123!",
                "role": "cashier",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 403)

    def test_unauthenticated_user_cannot_create_staff(self):
        response = self.client.post(
            self.staff_url,
            {
                "username": "unauth_staff",
                "email": "unauth@example.com",
                "password": "StaffPass123!",
                "confirm_password": "StaffPass123!",
                "role": "cashier",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 401)

    def test_pending_owner_cannot_create_staff(self):
        pending_pharmacy = Pharmacy.objects.create(
            name="Pending Pharmacy",
            owner_name="Pending Owner",
            email="pending@example.com",
            phone="01722222222",
            address="Dhaka",
            status="pending",
        )

        pending_owner = User.objects.create_user(
            username="pending_owner",
            password="TestPass123!",
            role="pharmacy_owner",
            pharmacy=pending_pharmacy,
        )

        self.client.force_authenticate(user=pending_owner)

        response = self.client.post(
            self.staff_url,
            {
                "username": "pending_staff",
                "email": "pendingstaff@example.com",
                "password": "StaffPass123!",
                "confirm_password": "StaffPass123!",
                "role": "cashier",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 403)

    # ---------------------------------
    # STAFF SECURITY TESTS
    # ---------------------------------

    def test_owner_cannot_create_platform_admin_as_staff(self):
        self.client.force_authenticate(user=self.owner)

        response = self.client.post(
            self.staff_url,
            {
                "username": "fake_admin",
                "email": "fakeadmin@example.com",
                "password": "StaffPass123!",
                "confirm_password": "StaffPass123!",
                "role": "platform_admin",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertFalse(
            User.objects.filter(username="fake_admin").exists()
        )

    def test_staff_cannot_be_assigned_to_another_pharmacy(self):
        other_pharmacy = Pharmacy.objects.create(
            name="Other Pharmacy",
            owner_name="Other Owner",
            email="other@example.com",
            phone="01744444444",
            address="Chattogram",
            status="approved",
        )

        self.client.force_authenticate(user=self.owner)

        response = self.client.post(
            self.staff_url,
            {
                "username": "isolated_staff",
                "email": "isolated@example.com",
                "password": "StaffPass123!",
                "confirm_password": "StaffPass123!",
                "role": "cashier",
                "pharmacy": other_pharmacy.id,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)

        staff = User.objects.get(username="isolated_staff")

        self.assertEqual(staff.pharmacy_id, self.pharmacy.id)
        self.assertNotEqual(staff.pharmacy_id, other_pharmacy.id)

    def test_suspended_owner_cannot_create_staff(self):
        self.pharmacy.status = "suspended"
        self.pharmacy.save(update_fields=["status"])

        self.client.force_authenticate(user=self.owner)

        response = self.client.post(
            self.staff_url,
            {
                "username": "suspended_staff",
                "email": "suspendedstaff@example.com",
                "password": "StaffPass123!",
                "confirm_password": "StaffPass123!",
                "role": "cashier",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 403)
        self.assertFalse(
            User.objects.filter(username="suspended_staff").exists()
        )

    # ---------------------------------
    # APPROVED PHARMACY PERMISSION
    # ---------------------------------

    def check_approved_permission(self, user):
        factory = APIRequestFactory()
        raw_request = factory.get("/test/")
        force_authenticate(raw_request, user=user)

        view = APIView()
        request = view.initialize_request(raw_request)

        permission = ApprovedPharmacyPermission()

        return permission.has_permission(request, view)

    def test_approved_owner_passes_operational_permission(self):
        self.assertTrue(
            self.check_approved_permission(self.owner)
        )

    def test_pending_owner_fails_operational_permission(self):
        pending_pharmacy = Pharmacy.objects.create(
            name="Pending Permission Pharmacy",
            owner_name="Pending Owner",
            email="pendingpermission@example.com",
            phone="01733333333",
            address="Dhaka",
            status="pending",
        )

        pending_owner = User.objects.create_user(
            username="pending_permission_owner",
            password="TestPass123!",
            role="pharmacy_owner",
            pharmacy=pending_pharmacy,
        )

        self.assertFalse(
            self.check_approved_permission(pending_owner)
        )

    def test_suspended_owner_fails_operational_permission(self):
        self.pharmacy.status = "suspended"
        self.pharmacy.save(update_fields=["status"])

        self.assertFalse(
            self.check_approved_permission(self.owner)
        )

    def test_inactive_pharmacy_fails_operational_permission(self):
        self.pharmacy.is_active = False
        self.pharmacy.save(update_fields=["is_active"])

        self.assertFalse(
            self.check_approved_permission(self.owner)
        )

    def test_platform_admin_fails_operational_permission(self):
        self.assertFalse(
            self.check_approved_permission(self.platform_admin)
        )

    # ---------------------------------
    # PASSWORD VALIDATION TESTS
    # ---------------------------------

    def test_registration_rejects_short_password(self):
        data = self.registration_data()
        data["password"] = "Ab1!"
        data["confirm_password"] = "Ab1!"

        response = self.client.post(
            self.register_url,
            data,
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertFalse(
            User.objects.filter(username="new_owner").exists()
        )

    def test_registration_rejects_common_password(self):
        data = self.registration_data()
        data["password"] = "password"
        data["confirm_password"] = "password"

        response = self.client.post(
            self.register_url,
            data,
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_registration_rejects_numeric_password(self):
        data = self.registration_data()
        data["password"] = "1234567890"
        data["confirm_password"] = "1234567890"

        response = self.client.post(
            self.register_url,
            data,
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_staff_creation_rejects_weak_password(self):
        self.client.force_authenticate(user=self.owner)

        response = self.client.post(
            self.staff_url,
            {
                "username": "weak_password_staff",
                "email": "weakstaff@example.com",
                "password": "password",
                "confirm_password": "password",
                "role": "cashier",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertFalse(
            User.objects.filter(
                username="weak_password_staff"
            ).exists()
        )

    # ---------------------------------
    # DATABASE SECURITY CONSTRAINT TESTS
    # ---------------------------------

    def test_database_rejects_case_insensitive_duplicate_username(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                User.objects.create_user(
                    username="TEST_OWNER",
                    email="different@example.com",
                    password="TestPass123!",
                    role="pharmacy_owner",
                    pharmacy=self.pharmacy,
                )

    def test_database_rejects_case_insensitive_duplicate_email(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                User.objects.create_user(
                    username="different_username",
                    email="OWNER@EXAMPLE.COM",
                    password="TestPass123!",
                    role="pharmacy_owner",
                    pharmacy=self.pharmacy,
                )

    def test_pharmacy_cannot_be_deleted_while_users_exist(self):
        with self.assertRaises(ProtectedError):
            self.pharmacy.delete()

        self.assertTrue(
            Pharmacy.objects.filter(id=self.pharmacy.id).exists()
        )
        self.assertTrue(
            User.objects.filter(id=self.owner.id).exists()
        )

    # ---------------------------------
    # PASSWORD SIMILARITY TEST
    # ---------------------------------

    def test_registration_rejects_password_similar_to_username(self):
        data = self.registration_data()
        data["password"] = "new_owner"
        data["confirm_password"] = "new_owner"

        response = self.client.post(
            self.register_url,
            data,
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertFalse(
            User.objects.filter(username="new_owner").exists()
        )

    # ---------------------------------
    # DATABASE CONFLICT API TESTS
    # ---------------------------------

    @patch(
        "accounts.views.OwnerRegistrationSerializer.create",
        side_effect=IntegrityError("Simulated database conflict"),
    )
    def test_registration_returns_409_on_database_conflict(self, mock_create):
        response = self.client.post(
            self.register_url,
            self.registration_data(),
            format="json",
        )

        self.assertEqual(response.status_code, 409)
        self.assertIn("detail", response.data)

    @patch(
        "accounts.views.StaffCreationSerializer.create",
        side_effect=IntegrityError("Simulated database conflict"),
    )
    def test_staff_creation_returns_409_on_database_conflict(self, mock_create):
        self.client.force_authenticate(user=self.owner)

        response = self.client.post(
            self.staff_url,
            {
                "username": "conflict_staff",
                "email": "conflict@example.com",
                "password": "StaffPass123!",
                "confirm_password": "StaffPass123!",
                "role": "cashier",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 409)
        self.assertIn("detail", response.data)

    # ---------------------------------
    # EMAIL VERIFICATION TESTS
    # ---------------------------------

    def create_unverified_user(self):
        return User.objects.create_user(
            username="verify_test_user",
            email="verifytest@example.com",
            password="StrongPass123!",
            role="pharmacy_owner",
            pharmacy=self.pharmacy,
            is_email_verified=False,
        )

    def test_valid_email_verification_token(self):
        user = self.create_unverified_user()

        uid = urlsafe_base64_encode(force_bytes(user.pk))
        token = email_verification_token.make_token(user)

        verify_url = reverse(
            "verify_email",
            kwargs={
                "uidb64": uid,
                "token": token,
            },
        )

        response = self.client.get(verify_url)

        self.assertEqual(response.status_code, 200)

        user.refresh_from_db()
        self.assertTrue(user.is_email_verified)

    def test_invalid_email_verification_token(self):
        user = self.create_unverified_user()

        uid = urlsafe_base64_encode(force_bytes(user.pk))

        verify_url = reverse(
            "verify_email",
            kwargs={
                "uidb64": uid,
                "token": "invalid-token",
            },
        )

        response = self.client.get(verify_url)

        self.assertEqual(response.status_code, 400)

        user.refresh_from_db()
        self.assertFalse(user.is_email_verified)

    @override_settings(PASSWORD_RESET_TIMEOUT=-1)
    def test_expired_email_verification_token(self):
        user = self.create_unverified_user()

        uid = urlsafe_base64_encode(force_bytes(user.pk))
        token = email_verification_token.make_token(user)

        verify_url = reverse(
            "verify_email",
            kwargs={
                "uidb64": uid,
                "token": token,
            },
        )

        response = self.client.get(verify_url)

        self.assertEqual(response.status_code, 400)

        user.refresh_from_db()
        self.assertFalse(user.is_email_verified)

    def test_email_verification_token_cannot_be_reused(self):
        user = self.create_unverified_user()

        uid = urlsafe_base64_encode(force_bytes(user.pk))
        token = email_verification_token.make_token(user)

        verify_url = reverse(
            "verify_email",
            kwargs={
                "uidb64": uid,
                "token": token,
            },
        )

        first_response = self.client.get(verify_url)

        self.assertEqual(first_response.status_code, 200)

        user.refresh_from_db()
        self.assertTrue(user.is_email_verified)

        second_response = self.client.get(verify_url)

        self.assertEqual(second_response.status_code, 200)
        self.assertIn(
            "already verified",
            second_response.data["message"].lower(),
        )

    # ---------------------------------
    # PASSWORD RESET TESTS
    # ---------------------------------

    @patch("accounts.views.send_password_reset_email")
    def test_password_reset_request_sends_email(
        self,
        mock_send_email,
    ):
        response = self.client.post(
            reverse("password_reset_request"),
            {"email": self.owner.email},
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        mock_send_email.assert_called_once_with(self.owner)

    @patch("accounts.views.send_password_reset_email")
    def test_password_reset_unknown_email_returns_same_response(
        self,
        mock_send_email,
    ):
        response = self.client.post(
            reverse("password_reset_request"),
            {"email": "unknown@example.com"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        mock_send_email.assert_not_called()

    @patch("accounts.views.send_password_reset_email")
    def test_unverified_user_does_not_receive_password_reset_email(
        self,
        mock_send_email,
    ):
        user = self.create_unverified_user()

        response = self.client.post(
            reverse("password_reset_request"),
            {"email": user.email},
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        mock_send_email.assert_not_called()

    def test_valid_password_reset_token_changes_password(self):
        uid = urlsafe_base64_encode(force_bytes(self.owner.pk))

        token = default_token_generator.make_token(self.owner)

        response = self.client.post(
            reverse("password_reset_confirm"),
            {
                "uidb64": uid,
                "token": token,
                "new_password": "NewStrongPass456!",
                "confirm_password": "NewStrongPass456!",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        self.owner.refresh_from_db()

        self.assertTrue(
            self.owner.check_password("NewStrongPass456!")
        )

        self.assertFalse(
            default_token_generator.check_token(self.owner, token)
        )

    def test_password_reset_token_cannot_be_reused(self):
        uid = urlsafe_base64_encode(force_bytes(self.owner.pk))
        token = default_token_generator.make_token(self.owner)

        first_response = self.client.post(
            reverse("password_reset_confirm"),
            {
                "uidb64": uid,
                "token": token,
                "new_password": "NewStrongPass456!",
                "confirm_password": "NewStrongPass456!",
            },
            format="json",
        )

        self.assertEqual(first_response.status_code, 200)

        second_response = self.client.post(
            reverse("password_reset_confirm"),
            {
                "uidb64": uid,
                "token": token,
                "new_password": "AnotherStrongPass789!",
                "confirm_password": "AnotherStrongPass789!",
            },
            format="json",
        )

        self.assertEqual(second_response.status_code, 400)

    def test_password_reset_rejects_mismatched_passwords(self):
        uid = urlsafe_base64_encode(force_bytes(self.owner.pk))

        token = default_token_generator.make_token(self.owner)

        response = self.client.post(
            reverse("password_reset_confirm"),
            {
                "uidb64": uid,
                "token": token,
                "new_password": "NewStrongPass456!",
                "confirm_password": "DifferentStrongPass789!",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_password_reset_rejects_invalid_token(self):
        uid = urlsafe_base64_encode(force_bytes(self.owner.pk))

        response = self.client.post(
            reverse("password_reset_confirm"),
            {
                "uidb64": uid,
                "token": "invalid-token",
                "new_password": "NewStrongPass456!",
                "confirm_password": "NewStrongPass456!",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    # ---------------------------------
    # RATE LIMITING TESTS
    # ---------------------------------

    @patch("accounts.views.send_password_reset_email")
    def test_password_reset_request_rate_limit(
        self,
        mock_send_email,
    ):
        cache.clear()

        url = reverse("password_reset_request")

        # First 5 requests should be allowed.
        for _ in range(5):
            response = self.client.post(
                url,
                {"email": self.owner.email},
                format="json",
            )

            self.assertEqual(response.status_code, 200)

        # 6th request should be throttled.
        response = self.client.post(
            url,
            {"email": self.owner.email},
            format="json",
        )

        self.assertEqual(response.status_code, 429)

        self.assertEqual(mock_send_email.call_count, 5)

    @override_settings(PASSWORD_RESET_TIMEOUT=-1)
    def test_expired_password_reset_token_is_rejected(self):

        from django.contrib.auth.tokens import default_token_generator

        uid = urlsafe_base64_encode(force_bytes(self.owner.pk))
        token = default_token_generator.make_token(self.owner)

        response = self.client.post(
            reverse("password_reset_confirm"),
            {
                "uidb64": uid,
                "token": token,
                "new_password": "NewStrongPass456!",
                "confirm_password": "NewStrongPass456!",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)

        self.owner.refresh_from_db()

        self.assertTrue(
            self.owner.check_password("TestPass123!")
        )

    @patch("accounts.views.send_password_reset_email")
    def test_inactive_user_does_not_receive_password_reset_email(
        self,
        mock_send_email,
    ):
        self.owner.is_active = False
        self.owner.save(update_fields=["is_active"])

        response = self.client.post(
            reverse("password_reset_request"),
            {"email": self.owner.email},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        mock_send_email.assert_not_called()




    def test_old_access_token_is_rejected_after_password_reset(self):
        # 1. Login and obtain an access token.
        login_response = self.client.post(
            self.login_url,
            {
                "username": self.owner.username,
                "password": "TestPass123!",
            },
            format="json",
        )

        self.assertEqual(login_response.status_code, 200)

        old_access_token = login_response.data["access"]

        # 2. Generate a valid password reset token.
        uid = urlsafe_base64_encode(force_bytes(self.owner.pk))
        reset_token = default_token_generator.make_token(self.owner)

        # 3. Reset the password.
        reset_response = self.client.post(
            reverse("password_reset_confirm"),
            {
                "uidb64": uid,
                "token": reset_token,
                "new_password": "NewStrongPass456!",
                "confirm_password": "NewStrongPass456!",
            },
            format="json",
        )

        self.assertEqual(reset_response.status_code, 200)

        # 4. Try accessing the protected dashboard with the old token.
        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {old_access_token}"
        )

        dashboard_response = self.client.get(
            reverse("dashboard")
        )

        self.assertEqual(dashboard_response.status_code, 401)



    def test_old_refresh_token_is_rejected_after_password_reset(self):
        # 1. Login and obtain tokens.
        login_response = self.client.post(
            self.login_url,
            {
                "username": self.owner.username,
                "password": "TestPass123!",
            },
            format="json",
        )

        self.assertEqual(login_response.status_code, 200)

        old_refresh_token = login_response.data["refresh"]

        # 2. Generate password reset token.
        uid = urlsafe_base64_encode(force_bytes(self.owner.pk))
        reset_token = default_token_generator.make_token(self.owner)

        # 3. Reset password.
        reset_response = self.client.post(
            reverse("password_reset_confirm"),
            {
                "uidb64": uid,
                "token": reset_token,
                "new_password": "NewStrongPass456!",
                "confirm_password": "NewStrongPass456!",
            },
            format="json",
        )

        self.assertEqual(reset_response.status_code, 200)

        # 4. Try refreshing with the old refresh token.
        refresh_response = self.client.post(
            reverse("token_refresh"),
            {"refresh": old_refresh_token},
            format="json",
        )

        self.assertEqual(refresh_response.status_code, 401)


    def test_email_verification_rate_limit(self):
        cache.clear()

        user = self.create_unverified_user()

        uid = urlsafe_base64_encode(force_bytes(user.pk))
        token = email_verification_token.make_token(user)

        verify_url = reverse(
            "verify_email",
            kwargs={
                "uidb64": uid,
                "token": token,
            },
        )

        # First 10 requests should be allowed.
        for _ in range(10):
            response = self.client.get(verify_url)
            self.assertEqual(response.status_code, 200)

        # 11th request should be throttled.
        response = self.client.get(verify_url)

        self.assertEqual(response.status_code, 429)





