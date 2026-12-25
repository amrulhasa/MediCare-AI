
import threading

from django.contrib.auth import get_user_model
from django.urls import reverse
from django.test import TestCase, TransactionTestCase
from django.db import IntegrityError, transaction, close_old_connections

from rest_framework.test import APIClient

from .models import Pharmacy, PharmacyAuditLog


User = get_user_model()


class PharmacyAPITests(TestCase):

    def setUp(self):

        self.client = APIClient()

        self.pharmacy1 = Pharmacy.objects.create(
            name="Test Pharmacy One",
            owner_name="Owner One",
            email="one@example.com",
            phone="01711111111",
            address="Dhaka",
            status="approved",
            is_verified=True,
            is_active=True,
        )

        self.pharmacy2 = Pharmacy.objects.create(
            name="Test Pharmacy Two",
            owner_name="Owner Two",
            email="two@example.com",
            phone="01822222222",
            address="Chittagong",
            status="approved",
            is_verified=True,
            is_active=True,
        )

        self.owner = User.objects.create_user(
            username="pharmacy_owner_test",
            password="TestPass123!",
            role="pharmacy_owner",
            pharmacy=self.pharmacy1,
        )

        self.manager = User.objects.create_user(
            username="pharmacy_manager_test",
            password="TestPass123!",
            role="manager",
            pharmacy=self.pharmacy1,
        )

        self.platform_admin = User.objects.create_user(
            username="platform_admin_test",
            password="TestPass123!",
            role="platform_admin",
            pharmacy=None,
        )

        self.other_owner = User.objects.create_user(
            username="other_pharmacy_owner",
            password="TestPass123!",
            role="pharmacy_owner",
            pharmacy=self.pharmacy2,
        )

        self.list_url = reverse("pharmacy-list")

    def detail_url(self, pharmacy):

        return reverse(
            "pharmacy-detail",
            kwargs={"pk": pharmacy.pk}
        )

    def authenticate(self, user):

        self.client.force_authenticate(user=user)

    # ---------------------------------
    # QUERYSET AND TENANT ISOLATION
    # ---------------------------------

    def test_platform_admin_can_list_all_pharmacies(self):

        self.authenticate(self.platform_admin)

        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 2)

    def test_owner_can_only_list_own_pharmacy(self):

        self.authenticate(self.owner)

        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["id"], self.pharmacy1.id)

    def test_user_without_pharmacy_sees_no_pharmacies(self):

        user = User.objects.create_user(
            username="no_pharmacy_user",
            password="TestPass123!",
            role="manager",
            pharmacy=None,
        )

        self.authenticate(user)

        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 0)

    def test_owner_cannot_retrieve_other_pharmacy(self):

        self.authenticate(self.owner)

        response = self.client.get(
            self.detail_url(self.pharmacy2)
        )

        self.assertEqual(response.status_code, 404)

    # ---------------------------------
    # PHARMACY UPDATE PERMISSIONS
    # ---------------------------------

    def test_owner_can_update_own_pharmacy(self):

        self.authenticate(self.owner)

        response = self.client.patch(
            self.detail_url(self.pharmacy1),
            {"name": "Updated Pharmacy Name"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        self.pharmacy1.refresh_from_db()

        self.assertEqual(
            self.pharmacy1.name,
            "Updated Pharmacy Name"
        )

    def test_manager_cannot_update_pharmacy(self):

        self.authenticate(self.manager)

        response = self.client.patch(
            self.detail_url(self.pharmacy1),
            {"name": "Unauthorized Update"},
            format="json",
        )

        self.assertEqual(response.status_code, 403)

    def test_owner_cannot_update_another_pharmacy(self):

        self.authenticate(self.owner)

        response = self.client.patch(
            self.detail_url(self.pharmacy2),
            {"name": "Unauthorized Update"},
            format="json",
        )

        self.assertEqual(response.status_code, 404)

    # ---------------------------------
    # PROTECTED FIELDS
    # ---------------------------------

    def test_owner_cannot_change_approval_fields(self):

        self.authenticate(self.owner)

        response = self.client.patch(
            self.detail_url(self.pharmacy1),
            {
                "status": "suspended",
                "is_verified": False,
                "is_active": False,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        self.pharmacy1.refresh_from_db()

        self.assertEqual(self.pharmacy1.status, "approved")
        self.assertTrue(self.pharmacy1.is_verified)
        self.assertTrue(self.pharmacy1.is_active)

    def test_platform_admin_cannot_change_status_through_normal_update(self):

        self.authenticate(self.platform_admin)

        response = self.client.patch(
            self.detail_url(self.pharmacy1),
            {"status": "suspended"},
            format="json",
        )

        self.assertEqual(response.status_code, 403)

        self.pharmacy1.refresh_from_db()

        self.assertEqual(self.pharmacy1.status, "approved")

    # ---------------------------------
    # PHARMACY CREATION
    # ---------------------------------

    def test_platform_admin_can_create_pharmacy(self):

        self.authenticate(self.platform_admin)

        response = self.client.post(
            self.list_url,
            {
                "name": "New Pharmacy",
                "owner_name": "New Owner",
                "email": "new@example.com",
                "phone": "01933333333",
                "address": "Sylhet",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)

        pharmacy = Pharmacy.objects.get(
            email="new@example.com"
        )

        self.assertEqual(pharmacy.status, "pending")
        self.assertTrue(pharmacy.is_active)
        self.assertFalse(pharmacy.is_verified)

    def test_owner_cannot_create_pharmacy(self):

        self.authenticate(self.owner)

        response = self.client.post(
            self.list_url,
            {
                "name": "Unauthorized Pharmacy",
                "owner_name": "Unauthorized Owner",
                "email": "unauthorized@example.com",
                "phone": "01944444444",
                "address": "Dhaka",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 403)

    # ---------------------------------
    # APPROVAL WORKFLOW
    # ---------------------------------

    def test_platform_admin_can_approve_pending_pharmacy(self):

        self.authenticate(self.platform_admin)

        pending = Pharmacy.objects.create(
            name="Pending Pharmacy",
            owner_name="Pending Owner",
            email="pending@example.com",
            phone="01955555555",
            address="Dhaka",
            status="pending",
        )

        response = self.client.post(
            reverse(
                "pharmacy-approve",
                kwargs={"pk": pending.pk}
            )
        )

        self.assertEqual(response.status_code, 200)

        pending.refresh_from_db()

        self.assertEqual(pending.status, "approved")
        self.assertTrue(pending.is_verified)
        self.assertTrue(pending.is_active)

    def test_platform_admin_can_reject_pending_pharmacy(self):

        self.authenticate(self.platform_admin)

        pending = Pharmacy.objects.create(
            name="Reject Pharmacy",
            owner_name="Reject Owner",
            email="reject@example.com",
            phone="01966666666",
            address="Dhaka",
            status="pending",
        )

        response = self.client.post(
            reverse(
                "pharmacy-reject",
                kwargs={"pk": pending.pk}
            )
        )

        self.assertEqual(response.status_code, 200)

        pending.refresh_from_db()

        self.assertEqual(pending.status, "rejected")
        self.assertFalse(pending.is_verified)
        self.assertTrue(pending.is_active)

    def test_platform_admin_can_suspend_approved_pharmacy(self):

        self.authenticate(self.platform_admin)

        response = self.client.post(
            reverse(
                "pharmacy-suspend",
                kwargs={"pk": self.pharmacy1.pk}
            )
        )

        self.assertEqual(response.status_code, 200)

        self.pharmacy1.refresh_from_db()

        self.assertEqual(self.pharmacy1.status, "suspended")
        self.assertTrue(self.pharmacy1.is_verified)
        self.assertTrue(self.pharmacy1.is_active)

    def test_platform_admin_can_reactivate_suspended_pharmacy(self):

        self.authenticate(self.platform_admin)

        self.pharmacy1.status = "suspended"
        self.pharmacy1.save(update_fields=["status"])

        response = self.client.post(
            reverse(
                "pharmacy-reactivate",
                kwargs={"pk": self.pharmacy1.pk}
            )
        )

        self.assertEqual(response.status_code, 200)

        self.pharmacy1.refresh_from_db()

        self.assertEqual(self.pharmacy1.status, "approved")
        self.assertTrue(self.pharmacy1.is_verified)
        self.assertTrue(self.pharmacy1.is_active)

    def test_cannot_reactivate_non_suspended_pharmacy(self):

        self.authenticate(self.platform_admin)

        response = self.client.post(
            reverse(
                "pharmacy-reactivate",
                kwargs={"pk": self.pharmacy1.pk}
            )
        )

        self.assertEqual(response.status_code, 400)

        self.pharmacy1.refresh_from_db()

        self.assertEqual(self.pharmacy1.status, "approved")

    def test_owner_cannot_approve_pharmacy(self):

        self.authenticate(self.owner)

        pending = Pharmacy.objects.create(
            name="Another Pending Pharmacy",
            owner_name="Pending Owner",
            email="anotherpending@example.com",
            phone="01977777777",
            address="Dhaka",
            status="pending",
        )

        response = self.client.post(
            reverse(
                "pharmacy-approve",
                kwargs={"pk": pending.pk}
            )
        )

        self.assertEqual(response.status_code, 403)

        pending.refresh_from_db()

        self.assertEqual(pending.status, "pending")

    # ---------------------------------
    # INVALID APPROVAL TRANSITIONS
    # ---------------------------------

    def test_cannot_approve_non_pending_pharmacy(self):

        self.authenticate(self.platform_admin)

        response = self.client.post(
            reverse(
                "pharmacy-approve",
                kwargs={"pk": self.pharmacy1.pk}
            )
        )

        self.assertEqual(response.status_code, 400)

    def test_cannot_reject_non_pending_pharmacy(self):

        self.authenticate(self.platform_admin)

        response = self.client.post(
            reverse(
                "pharmacy-reject",
                kwargs={"pk": self.pharmacy1.pk}
            )
        )

        self.assertEqual(response.status_code, 400)

    def test_cannot_suspend_non_approved_pharmacy(self):

        self.authenticate(self.platform_admin)

        pending = Pharmacy.objects.create(
            name="Pending Suspend Pharmacy",
            owner_name="Pending Owner",
            email="pendingsuspend@example.com",
            phone="01988888888",
            address="Dhaka",
            status="pending",
        )

        response = self.client.post(
            reverse(
                "pharmacy-suspend",
                kwargs={"pk": pending.pk}
            )
        )

        self.assertEqual(response.status_code, 400)

    # ---------------------------------
    # DELETE RESTRICTION
    # ---------------------------------

    def test_platform_admin_cannot_delete_pharmacy(self):

        self.authenticate(self.platform_admin)

        response = self.client.delete(
            self.detail_url(self.pharmacy1)
        )

        self.assertEqual(response.status_code, 403)

        self.assertTrue(
            Pharmacy.objects.filter(pk=self.pharmacy1.pk).exists()
        )

    def test_owner_cannot_delete_pharmacy(self):

        self.authenticate(self.owner)

        response = self.client.delete(
            self.detail_url(self.pharmacy1)
        )

        self.assertEqual(response.status_code, 403)

        self.assertTrue(
            Pharmacy.objects.filter(pk=self.pharmacy1.pk).exists()
        )

    # ---------------------------------
    # AUTHENTICATION
    # ---------------------------------

    def test_unauthenticated_user_cannot_list_pharmacies(self):

        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, 401)


class PharmacyEmailConstraintTests(TestCase):

    def setUp(self):

        self.pharmacy = Pharmacy.objects.create(
            name="Email Constraint Pharmacy",
            owner_name="Test Owner",
            email="constraint@example.com",
            phone="01711111111",
            address="Dhaka, Bangladesh",
            status="pending",
        )

    def test_database_rejects_case_insensitive_duplicate_pharmacy_email(self):

        with self.assertRaises(IntegrityError):
            with transaction.atomic():

                Pharmacy.objects.create(
                    name="Duplicate Email Pharmacy",
                    owner_name="Another Owner",
                    email="CONSTRAINT@EXAMPLE.COM",
                    phone="01722222222",
                    address="Dhaka, Bangladesh",
                    status="pending",
                )

        self.assertEqual(
            Pharmacy.objects.filter(
                email__iexact="constraint@example.com"
            ).count(),
            1
        )


# =========================================
# CONCURRENT APPROVAL TESTS
# =========================================

class PharmacyApprovalConcurrencyTests(TransactionTestCase):

    reset_sequences = True

    def setUp(self):

        self.platform_admin = User.objects.create_user(
            username="concurrent_admin",
            password="TestPass123!",
            role="platform_admin",
            pharmacy=None,
        )

        self.pending_pharmacy = Pharmacy.objects.create(
            name="Concurrent Test Pharmacy",
            owner_name="Concurrent Owner",
            email="concurrent@example.com",
            phone="01712345678",
            address="Dhaka",
            status="pending",
            is_verified=False,
            is_active=True,
        )

    def test_concurrent_approve_and_reject(self):

        pharmacy_id = self.pending_pharmacy.pk
        admin_id = self.platform_admin.pk

        barrier = threading.Barrier(2)

        results = []
        errors = []

        result_lock = threading.Lock()

        def send_request(action):

            close_old_connections()

            try:

                client = APIClient()

                admin = User.objects.get(pk=admin_id)

                client.force_authenticate(user=admin)

                url = reverse(
                    f"pharmacy-{action}",
                    kwargs={"pk": pharmacy_id}
                )

                barrier.wait(timeout=10)

                response = client.post(url)

                with result_lock:
                    results.append(response.status_code)

            except Exception as error:

                with result_lock:
                    errors.append(str(error))

            finally:

                close_old_connections()

        threads = [
            threading.Thread(
                target=send_request,
                args=("approve",)
            ),
            threading.Thread(
                target=send_request,
                args=("reject",)
            ),
        ]

        for thread in threads:
            thread.start()

        for thread in threads:
            thread.join(timeout=20)

        self.assertFalse(
            any(thread.is_alive() for thread in threads),
            "Concurrent requests did not finish in time."
        )

        self.assertEqual(errors, [])

        self.assertCountEqual(
            results,
            [200, 400]
        )

        self.pending_pharmacy.refresh_from_db()

        self.assertIn(
            self.pending_pharmacy.status,
            ["approved", "rejected"]
        )


class PharmacyAuditLogAPITests(TestCase):

    def setUp(self):

        self.client = APIClient()

        self.platform_admin = User.objects.create_user(
            username="audit_platform_admin",
            password="TestPass123!",
            role="platform_admin",
            pharmacy=None,
        )

        self.owner = User.objects.create_user(
            username="audit_owner",
            password="TestPass123!",
            role="pharmacy_owner",
            pharmacy=None,
        )

        self.manager = User.objects.create_user(
            username="audit_manager",
            password="TestPass123!",
            role="manager",
            pharmacy=None,
        )

        self.pending_pharmacy = Pharmacy.objects.create(
            name="Audit Pending Pharmacy",
            owner_name="Audit Owner",
            email="audit_pending@example.com",
            phone="01712345678",
            address="Dhaka",
            status="pending",
            is_verified=False,
        )

        self.approved_pharmacy = Pharmacy.objects.create(
            name="Audit Approved Pharmacy",
            owner_name="Approved Owner",
            email="audit_approved@example.com",
            phone="01812345678",
            address="Dhaka",
            status="approved",
            is_verified=True,
        )

        self.audit_url = reverse("pharmacy-audit-log-list")

    def authenticate(self, user):

        self.client.force_authenticate(user=user)

    def test_approve_creates_audit_log(self):

        self.authenticate(self.platform_admin)

        response = self.client.post(
            reverse(
                "pharmacy-approve",
                kwargs={"pk": self.pending_pharmacy.pk}
            )
        )

        self.assertEqual(response.status_code, 200)

        log = PharmacyAuditLog.objects.get(
            pharmacy=self.pending_pharmacy
        )

        self.assertEqual(log.actor, self.platform_admin)
        self.assertEqual(log.action, "approve")
        self.assertEqual(log.old_status, "pending")
        self.assertEqual(log.new_status, "approved")

    def test_reject_creates_audit_log(self):

        self.authenticate(self.platform_admin)

        response = self.client.post(
            reverse(
                "pharmacy-reject",
                kwargs={"pk": self.pending_pharmacy.pk}
            )
        )

        self.assertEqual(response.status_code, 200)

        log = PharmacyAuditLog.objects.get(
            pharmacy=self.pending_pharmacy
        )

        self.assertEqual(log.action, "reject")
        self.assertEqual(log.old_status, "pending")
        self.assertEqual(log.new_status, "rejected")

    def test_suspend_creates_audit_log(self):

        self.authenticate(self.platform_admin)

        response = self.client.post(
            reverse(
                "pharmacy-suspend",
                kwargs={"pk": self.approved_pharmacy.pk}
            )
        )

        self.assertEqual(response.status_code, 200)

        log = PharmacyAuditLog.objects.get(
            pharmacy=self.approved_pharmacy
        )

        self.assertEqual(log.action, "suspend")
        self.assertEqual(log.old_status, "approved")
        self.assertEqual(log.new_status, "suspended")

    def test_reactivate_creates_audit_log(self):

        self.authenticate(self.platform_admin)

        self.approved_pharmacy.status = "suspended"
        self.approved_pharmacy.save(update_fields=["status"])

        response = self.client.post(
            reverse(
                "pharmacy-reactivate",
                kwargs={"pk": self.approved_pharmacy.pk}
            )
        )

        self.assertEqual(response.status_code, 200)

        log = PharmacyAuditLog.objects.get(
            pharmacy=self.approved_pharmacy
        )

        self.assertEqual(log.actor, self.platform_admin)
        self.assertEqual(log.action, "reactivate")
        self.assertEqual(log.old_status, "suspended")
        self.assertEqual(log.new_status, "approved")

    def test_invalid_transition_does_not_create_audit_log(self):

        self.authenticate(self.platform_admin)

        response = self.client.post(
            reverse(
                "pharmacy-approve",
                kwargs={"pk": self.approved_pharmacy.pk}
            )
        )

        self.assertEqual(response.status_code, 400)

        self.assertEqual(
            PharmacyAuditLog.objects.count(),
            0
        )

    def test_platform_admin_can_view_audit_logs(self):

        self.authenticate(self.platform_admin)

        response = self.client.get(self.audit_url)

        self.assertEqual(response.status_code, 200)

    def test_owner_cannot_view_audit_logs(self):

        self.authenticate(self.owner)

        response = self.client.get(self.audit_url)

        self.assertEqual(response.status_code, 403)

    def test_manager_cannot_view_audit_logs(self):

        self.authenticate(self.manager)

        response = self.client.get(self.audit_url)

        self.assertEqual(response.status_code, 403)

    def test_unauthenticated_user_cannot_view_audit_logs(self):

        response = self.client.get(self.audit_url)

        self.assertEqual(response.status_code, 401)

    def test_audit_logs_cannot_be_created_through_api(self):

        self.authenticate(self.platform_admin)

        response = self.client.post(
            self.audit_url,
            {},
            format="json"
        )

        self.assertEqual(response.status_code, 403)

        self.assertEqual(
            PharmacyAuditLog.objects.count(),
            0
        )
