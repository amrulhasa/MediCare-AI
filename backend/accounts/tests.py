
from unittest.mock import MagicMock, patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AbstractUser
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
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import AuthenticationFailed

from pharmacy.models import Pharmacy
from pharmacy.permissions import ApprovedPharmacyPermission

from accounts.tokens import email_verification_token
from django.core import mail
from django.core.cache import cache
from rest_framework_simplejwt.token_blacklist.models import OutstandingToken, BlacklistedToken
from rest_framework_simplejwt.tokens import RefreshToken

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
    # STAFF LIST TESTS
    # ---------------------------------

    def test_owner_can_list_own_pharmacy_staff(self):
        User.objects.create_user(
            username="list_staff",
            email="liststaff@example.com",
            password="StaffPass123!",
            role="pharmacist",
            pharmacy=self.pharmacy,
        )

        self.client.force_authenticate(user=self.owner)

        response = self.client.get(self.staff_url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 2)

        usernames = [
            staff["username"]
            for staff in response.data
        ]

        self.assertIn("list_staff", usernames)
        self.assertIn("test_manager", usernames)

    def test_staff_list_does_not_expose_other_pharmacy_staff(self):
        other_pharmacy = Pharmacy.objects.create(
            name="Other Test Pharmacy",
            owner_name="Other Owner",
            email="other@example.com",
            phone="01722222222",
            address="Chittagong",
            status="approved",
            is_verified=True,
            is_active=True,
        )

        User.objects.create_user(
            username="other_staff",
            email="otherstaff@example.com",
            password="StaffPass123!",
            role="cashier",
            pharmacy=other_pharmacy,
        )

        self.client.force_authenticate(user=self.owner)

        response = self.client.get(self.staff_url)

        self.assertEqual(response.status_code, 200)

        usernames = [
            staff["username"]
            for staff in response.data
        ]

        self.assertNotIn("other_staff", usernames)

            # ---------------------------------
    # STAFF UPDATE TESTS
    # ---------------------------------

    def test_owner_can_update_own_staff(self):
        staff = User.objects.create_user(
            username="update_staff",
            email="updatestaff@example.com",
            password="StaffPass123!",
            role="pharmacist",
            pharmacy=self.pharmacy,
        )

        self.client.force_authenticate(user=self.owner)

        response = self.client.patch(
            reverse("staff_update", kwargs={"pk": staff.pk}),
            {
                "first_name": "Updated",
                "last_name": "Staff",
                "phone": "01612345678",
                "role": "manager",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        staff.refresh_from_db()

        self.assertEqual(staff.first_name, "Updated")
        self.assertEqual(staff.role, "manager")
        self.assertEqual(staff.phone, "01612345678")

    def test_owner_cannot_update_other_pharmacy_staff(self):
        other_pharmacy = Pharmacy.objects.create(
            name="Foreign Pharmacy",
            owner_name="Foreign Owner",
            email="foreign@example.com",
            phone="01733333333",
            address="Dhaka",
            status="approved",
            is_verified=True,
            is_active=True,
        )

        staff = User.objects.create_user(
            username="foreign_staff",
            email="foreignstaff@example.com",
            password="StaffPass123!",
            role="cashier",
            pharmacy=other_pharmacy,
        )

        self.client.force_authenticate(user=self.owner)

        response = self.client.patch(
            reverse("staff_update", kwargs={"pk": staff.pk}),
            {"first_name": "Hacked"},
            format="json",
        )

        self.assertEqual(response.status_code, 404)

        staff.refresh_from_db()
        self.assertNotEqual(staff.first_name, "Hacked")

    def test_staff_update_cannot_change_sensitive_fields(self):
        staff = User.objects.create_user(
            username="protected_staff",
            email="protectedstaff@example.com",
            password="StaffPass123!",
            role="pharmacist",
            pharmacy=self.pharmacy,
            is_email_verified=False,
        )
        self.client.force_authenticate(user=self.owner)

        response = self.client.patch(
            reverse("staff_update", kwargs={"pk": staff.pk}),
            {
                "username": "hacked_username",
                "email": "hacked@example.com",
                "is_active": False,
                "is_email_verified": True,
                "is_superuser": True,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        staff.refresh_from_db()

        self.assertEqual(staff.username, "protected_staff")
        self.assertEqual(staff.email, "protectedstaff@example.com")
        self.assertTrue(staff.is_active)
        self.assertFalse(staff.is_email_verified)
        self.assertFalse(staff.is_superuser)

            # ---------------------------------
    # STAFF STATUS UPDATE TESTS
    # ---------------------------------

    def test_owner_can_deactivate_own_staff(self):
        staff = User.objects.create_user(
            username="deactivate_staff",
            email="deactivate@example.com",
            password="StaffPass123!",
            role="pharmacist",
            pharmacy=self.pharmacy,
            is_email_verified=True,
        )

        self.client.force_authenticate(user=self.owner)

        response = self.client.patch(
            reverse("staff_status_update", kwargs={"pk": staff.pk}),
            {"is_active": False},
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        staff.refresh_from_db()

        self.assertFalse(staff.is_active)
        self.assertEqual(response.data["is_active"], False)

    def test_owner_can_reactivate_own_staff(self):
        staff = User.objects.create_user(
            username="reactivate_staff",
            email="reactivate@example.com",
            password="StaffPass123!",
            role="pharmacist",
            pharmacy=self.pharmacy,
            is_active=False,
            is_email_verified=True,
        )

        self.client.force_authenticate(user=self.owner)

        response = self.client.patch(
            reverse("staff_status_update", kwargs={"pk": staff.pk}),
            {"is_active": True},
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        staff.refresh_from_db()

        self.assertTrue(staff.is_active)
        self.assertEqual(response.data["is_active"], True)

    def test_deactivation_blacklists_staff_refresh_tokens(self):
        staff = User.objects.create_user(
            username="token_staff",
            email="tokenstaff@example.com",
            password="StaffPass123!",
            role="pharmacist",
            pharmacy=self.pharmacy,
            is_active=True,
            is_email_verified=True,
        )

        refresh = RefreshToken.for_user(staff)

        outstanding_token = OutstandingToken.objects.get(
            user=staff,
            jti=refresh["jti"],
        )

        self.client.force_authenticate(user=self.owner)

        response = self.client.patch(
            reverse("staff_status_update", kwargs={"pk": staff.pk}),
            {"is_active": False},
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        self.assertTrue(
            BlacklistedToken.objects.filter(
                token=outstanding_token
            ).exists()
        )

    def test_deactivated_staff_access_token_is_rejected(self):
        staff: AbstractUser = User.objects.create_user(
            username="inactive_token_staff",
            email="inactive_token@example.com",
            password="StaffPass123!",
            role="pharmacist",
            pharmacy=self.pharmacy,
            is_active=True,
            is_email_verified=True,
        )

        refresh = RefreshToken.for_user(staff)
        access_token = refresh.access_token

        self.client.force_authenticate(user=self.owner)

        response = self.client.patch(
            reverse("staff_status_update", kwargs={"pk": staff.pk}),
            {"is_active": False},
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        authentication = JWTAuthentication()

        with self.assertRaises(AuthenticationFailed):
            authentication.get_user(access_token)

    def test_owner_cannot_deactivate_other_pharmacy_staff(self):
        other_pharmacy: Pharmacy = Pharmacy.objects.create(
            name="Other Test Pharmacy",
            owner_name="Other Owner",
            email="other@example.com",
            phone="01722222222",
            address="Chittagong",
            status="approved",
            is_verified=True,
            is_active=True,
        )

        other_staff = User.objects.create_user(
            username="other_pharmacy_staff",
            email="otherstaff@example.com",
            password="StaffPass123!",
            role="pharmacist",
            pharmacy=other_pharmacy,
            is_active=True,
            is_email_verified=True,
        )

        self.client.force_authenticate(user=self.owner)

        response = self.client.patch(
            reverse("staff_status_update", kwargs={"pk": other_staff.pk}),
            {"is_active": False},
            format="json",
        )

        self.assertEqual(response.status_code, 404)

        other_staff.refresh_from_db()
        self.assertTrue(other_staff.is_active)

    def test_staff_status_update_rejects_non_boolean_values(self):
        staff: AbstractUser = User.objects.create_user(
            username="invalid_status_staff",
            email="invalidstatus@example.com",
            password="StaffPass123!",
            role="pharmacist",
            pharmacy=self.pharmacy,
            is_active=True,
            is_email_verified=True,
        )

        self.client.force_authenticate(user=self.owner)

        invalid_values = ["false", "true", 1, 0, None]

        for value in invalid_values:
            response = self.client.patch(
                reverse("staff_status_update", kwargs={"pk": staff.pk}),
                {"is_active": value},
                format="json",
            )

            self.assertEqual(response.status_code, 400)

        staff.refresh_from_db()
        self.assertTrue(staff.is_active)

    def test_staff_status_update_rejects_unchanged_status(self):
        staff: AbstractUser = User.objects.create_user(
            username="unchanged_status_staff",
            email="unchanged@example.com",
            password="StaffPass123!",
            role="pharmacist",
            pharmacy=self.pharmacy,
            is_active=False,
            is_email_verified=True,
        )

        self.client.force_authenticate(user=self.owner)

        response = self.client.patch(
            reverse("staff_status_update", kwargs={"pk": staff.pk}),
            {"is_active": False},
            format="json",
        )

        self.assertEqual(response.status_code, 400)

        staff.refresh_from_db()
        self.assertFalse(staff.is_active)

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


    # ---------------------------------
    # STAFF RESEND VERIFICATION TESTS
    # ---------------------------------

    @patch("accounts.views.send_email_verification")
    def test_owner_can_resend_staff_verification_email(
        self,
        mock_send_email,
    ):
        staff = User.objects.create_user(
            username="resend_staff",
            email="resendstaff@example.com",
            password=None,
            role="pharmacist",
            pharmacy=self.pharmacy,
            is_email_verified=False,
        )

        self.client.force_authenticate(user=self.owner)

        response = self.client.post(
            reverse(
                "staff_resend_verification",
                kwargs={"pk": staff.pk},
            ),
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        mock_send_email.assert_called_once_with(staff)

    @patch("accounts.views.send_email_verification")
    def test_verified_staff_cannot_resend_verification_email(
        self,
        mock_send_email,
    ):
        staff = User.objects.create_user(
            username="verified_resend_staff",
            email="verifiedresend@example.com",
            password=None,
            role="pharmacist",
            pharmacy=self.pharmacy,
            is_email_verified=True,
        )

        self.client.force_authenticate(user=self.owner)

        response = self.client.post(
            reverse(
                "staff_resend_verification",
                kwargs={"pk": staff.pk},
            ),
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        mock_send_email.assert_not_called()

    @patch("accounts.views.send_email_verification")
    def test_inactive_staff_cannot_resend_verification_email(
        self,
        mock_send_email,
    ):
        staff = User.objects.create_user(
            username="inactive_resend_staff",
            email="inactiveresend@example.com",
            password=None,
            role="pharmacist",
            pharmacy=self.pharmacy,
            is_active=False,
            is_email_verified=False,
        )

        self.client.force_authenticate(user=self.owner)

        response = self.client.post(
            reverse(
                "staff_resend_verification",
                kwargs={"pk": staff.pk},
            ),
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        mock_send_email.assert_not_called()

    @patch("accounts.views.send_email_verification")
    def test_owner_cannot_resend_other_pharmacy_staff_verification(
        self,
        mock_send_email,
    ):
        other_pharmacy = Pharmacy.objects.create(
            name="Other Resend Pharmacy",
            owner_name="Other Owner",
            email="otherresend@example.com",
            phone="01733333333",
            address="Dhaka",
            status="approved",
            is_verified=True,
            is_active=True,
        )

        staff = User.objects.create_user(
            username="other_resend_staff",
            email="otherresendstaff@example.com",
            password=None,
            role="pharmacist",
            pharmacy=other_pharmacy,
            is_email_verified=False,
        )

        self.client.force_authenticate(user=self.owner)

        response = self.client.post(
            reverse(
                "staff_resend_verification",
                kwargs={"pk": staff.pk},
            ),
            format="json",
        )

        self.assertEqual(response.status_code, 404)
        mock_send_email.assert_not_called()

    @patch(
        "accounts.views.send_email_verification",
        side_effect=Exception("SMTP server unavailable"),
    )
    def test_resend_verification_returns_503_when_email_fails(
        self,
        mock_send_email,
    ):
        staff = User.objects.create_user(
            username="smtp_resend_staff",
            email="smtp_resend@example.com",
            password=None,
            role="pharmacist",
            pharmacy=self.pharmacy,
            is_email_verified=False,
        )

        self.client.force_authenticate(user=self.owner)

        response = self.client.post(
            reverse(
                "staff_resend_verification",
                kwargs={"pk": staff.pk},
            ),
            format="json",
        )

        self.assertEqual(response.status_code, 503)
        mock_send_email.assert_called_once_with(staff)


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

    def test_owner_can_create_staff_without_password(self):
        self.client.force_authenticate(user=self.owner)

        response = self.client.post(
            self.staff_url,
            {
                "username": "staff_without_password",
                "email": "staffwithoutpassword@example.com",
                "first_name": "New",
                "last_name": "Staff",
                "phone": "01611111111",
                "role": "cashier",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)

        staff = User.objects.get(
            username="staff_without_password"
        )

        self.assertFalse(staff.has_usable_password())
        self.assertFalse(staff.is_email_verified)

    def test_manager_cannot_create_staff(self):
        self.client.force_authenticate(user=self.manager)

        response = self.client.post(
            self.staff_url,
            {
                "username": "unauthorized_staff",
                "email": "unauthorized@example.com",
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

    def test_staff_creation_does_not_accept_client_supplied_password(self):
        self.client.force_authenticate(user=self.owner)

        response = self.client.post(
            self.staff_url,
            {
                "username": "weak_password_staff",
                "email": "weakstaff@example.com",
                "role": "cashier",
                "password": "123",
                "confirm_password": "123",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)

        staff = User.objects.get(username="weak_password_staff")
        self.assertFalse(staff.has_usable_password())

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

    @patch("accounts.views.send_staff_password_setup_email")
    def test_staff_email_verification_sends_password_setup_email(
        self,
        mock_send_staff_password_setup_email: MagicMock,
    ):
        staff = User.objects.create_user(
            username="verify_staff_user",
            email="verifystaff@example.com",
            password=None,
            role="cashier",
            pharmacy=self.pharmacy,
            is_email_verified=False,
        )

        self.assertFalse(staff.has_usable_password())

        uid = urlsafe_base64_encode(force_bytes(staff.pk))
        token = email_verification_token.make_token(staff)

        verify_url = reverse(
            "verify_email",
            kwargs={
                "uidb64": uid,
                "token": token,
            },
        )

        response = self.client.get(verify_url)

        self.assertEqual(response.status_code, 200)

        staff.refresh_from_db()

        self.assertTrue(staff.is_email_verified)
        self.assertFalse(staff.has_usable_password())

        mock_send_staff_password_setup_email.assert_called_once_with(staff)

    @patch("accounts.views.send_staff_password_setup_email",
        side_effect=Exception("SMTP server unavailable"),
    )
    def test_staff_verification_succeeds_when_setup_email_fails(
        self,
        mock_send_email,
    ):
        staff = User.objects.create_user(
            username="verify_staff_failure",
            email="stafffailure@example.com",
            password=None,
            role="cashier",
            pharmacy=self.pharmacy,
            is_email_verified=False,
        )

        uid = urlsafe_base64_encode(force_bytes(staff.pk))
        token = email_verification_token.make_token(staff)

        verify_url = reverse(
            "verify_email",
            kwargs={
                "uidb64": uid,
                "token": token,
            },
        )

        response = self.client.get(verify_url)

        self.assertEqual(response.status_code, 200)

        staff.refresh_from_db()

        self.assertTrue(staff.is_email_verified)
        self.assertFalse(staff.has_usable_password())

        self.assertIn(
            "forgot password",
            response.data["message"].lower(),
        )

        mock_send_email.assert_called_once_with(staff)

    @patch("accounts.views.send_staff_password_setup_email")
    def test_owner_email_verification_does_not_send_password_setup_email(
        self,
        mock_send_staff_password_setup_email: MagicMock,
    ):
        user = self.create_unverified_user()

        self.assertTrue(user.has_usable_password())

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
        self.assertTrue(user.has_usable_password())

        mock_send_staff_password_setup_email.assert_not_called()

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

    @patch("accounts.views.send_password_reset_email")
    def test_verified_staff_without_password_can_request_password_setup(
        self,
        mock_send_email,
    ):
        staff = User.objects.create_user(
            username="verified_staff_setup",
            email="verifiedstaff@example.com",
            password=None,
            role="cashier",
            pharmacy=self.pharmacy,
            is_email_verified=True,
        )

        self.assertFalse(staff.has_usable_password())

        response = self.client.post(
            reverse("password_reset_request"),
            {"email": staff.email},
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        mock_send_email.assert_called_once_with(staff)

        staff.refresh_from_db()
        self.assertFalse(staff.has_usable_password())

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


    def test_verified_staff_can_set_initial_password(self):
        staff = User.objects.create_user(
            username="staff_initial_password",
            email="staffinitial@example.com",
            password=None,
            role="cashier",
            pharmacy=self.pharmacy,
            is_email_verified=True,
        )

        self.assertFalse(staff.has_usable_password())

        uid = urlsafe_base64_encode(force_bytes(staff.pk))
        token = default_token_generator.make_token(staff)

        response = self.client.post(
            reverse("password_reset_confirm"),
            {
                "uidb64": uid,
                "token": token,
                "new_password": "StaffStrongPass456!",
                "confirm_password": "StaffStrongPass456!",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        staff.refresh_from_db()

        self.assertTrue(staff.has_usable_password())
        self.assertTrue(
            staff.check_password("StaffStrongPass456!")
        )

        self.assertFalse(
            default_token_generator.check_token(staff, token)
        )


    def test_password_reset_token_cannot_be_reused(self):
        uid = urlsafe_base64_encode(force_bytes(self.owner.pk))
        token = default_token_generator.make_token(self.owner)

        reset_data = {
            "uidb64": uid,
            "token": token,
            "new_password": "NewStrongPass456!",
            "confirm_password": "NewStrongPass456!",
        }

        first_response = self.client.post(
            reverse("password_reset_confirm"),
            reset_data,
            format="json",
        )

        self.assertEqual(first_response.status_code, 200)

        second_response = self.client.post(
            reverse("password_reset_confirm"),
            reset_data,
            format="json",
        )

        self.assertEqual(second_response.status_code, 400)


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






    def test_password_reset_rejects_mismatched_passwords(self):
        uid = urlsafe_base64_encode(force_bytes(self.owner.pk))
        token = default_token_generator.make_token(self.owner)

        response = self.client.post(
            reverse("password_reset_confirm"),
            {
                "uidb64": uid,
                "token": token,
                "new_password": "NewStrongPass456!",
                "confirm_password": "DifferentStrongPass456!",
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
    @override_settings(PASSWORD_RESET_TIMEOUT=-1)
    def test_expired_password_reset_token_is_rejected(self):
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
        self.assertTrue(self.owner.check_password("TestPass123!"))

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

def test_old_refresh_token_is_rejected_after_password_reset(self):
    # Login and obtain the original refresh token.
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

    uid = urlsafe_base64_encode(force_bytes(self.owner.pk))
    reset_token = default_token_generator.make_token(self.owner)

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

    refresh_response = self.client.post(
        reverse("token_refresh"),
        {"refresh": old_refresh_token},
        format="json",
    )
    self.assertIn(refresh_response.status_code, (400, 401))


def test_email_verification_rate_limit(self):
    cache.clear()

    user = self.create_unverified_user()
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = email_verification_token.make_token(user)

    verify_url = reverse(
        "verify_email",
        kwargs={"uidb64": uid, "token": token},
    )

    for _ in range(10):
        response = self.client.get(verify_url)
        self.assertEqual(response.status_code, 200)

    response = self.client.get(verify_url)
    self.assertEqual(response.status_code, 429)

