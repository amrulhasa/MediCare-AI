
from datetime import date, timedelta
from threading import Barrier
from concurrent.futures import ThreadPoolExecutor

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import close_old_connections, connection
from django.db.models.deletion import ProtectedError
from django.test import (
    TestCase,
    TransactionTestCase,
    skipUnlessDBFeature,
)
from django.urls import reverse

from rest_framework.test import APIClient

from pharmacy.models import Pharmacy
from medicines.models import Medicine, MedicineBatch

from .models import Notification
from .services import (
    create_notification,
    generate_pharmacy_notifications,
)


User = get_user_model()


class NotificationModuleTests(TestCase):

    def setUp(self):

        self.client = APIClient()

        self.pharmacy1 = self.create_pharmacy(
            "Pharmacy One",
            "pharmacy1@test.com",
            "01711111111",
        )

        self.pharmacy2 = self.create_pharmacy(
            "Pharmacy Two",
            "pharmacy2@test.com",
            "01722222222",
        )

        self.owner = self.create_user(
            "owner1", "pharmacy_owner", self.pharmacy1
        )

        self.manager = self.create_user(
            "manager1", "manager", self.pharmacy1
        )

        self.pharmacist = self.create_user(
            "pharmacist1", "pharmacist", self.pharmacy1
        )

        self.cashier = self.create_user(
            "cashier1", "cashier", self.pharmacy1
        )

        self.inventory_manager = self.create_user(
            "inventory1", "inventory_manager", self.pharmacy1
        )

        self.accountant = self.create_user(
            "accountant1", "accountant", self.pharmacy1
        )

        self.other_owner = self.create_user(
            "owner2", "pharmacy_owner", self.pharmacy2
        )

        self.platform_admin = self.create_user(
            "platformadmin", "platform_admin", None
        )

        self.medicine = self.create_medicine(self.pharmacy1)

        self.notification_url = reverse("notification-list")

    def create_pharmacy(self, name, email, phone, **kwargs):

        data = {
            "name": name,
            "owner_name": "Test Owner",
            "email": email,
            "phone": phone,
            "address": "Dhaka",
            "status": "approved",
            "is_verified": True,
            "is_active": True,
        }

        data.update(kwargs)

        return Pharmacy.objects.create(**data)

    def create_user(self, username, role, pharmacy):

        return User.objects.create_user(
            username=username,
            password="TestPassword123!",
            role=role,
            pharmacy=pharmacy,
        )

    def create_medicine(self, pharmacy, **kwargs):

        data = {
            "pharmacy": pharmacy,
            "name": "Test Napa",
            "generic_name": "Paracetamol",
            "brand_name": "Beximco",
            "category": "Tablet",
            "unit_price": 1.50,
            "reorder_level": 20,
        }

        data.update(kwargs)

        return Medicine.objects.create(**data)

    def create_batch(self, medicine, **kwargs):

        data = {
            "medicine": medicine,
            "batch_number": "BATCH-001",
            "manufacturing_date": date(2025, 1, 1),
            "expiry_date": date.today() + timedelta(days=90),
            "quantity": 100,
            "purchase_price": 1.00,
            "selling_price": 1.50,
        }

        data.update(kwargs)

        return MedicineBatch.objects.create(**data)

    def create_test_notification(self, recipient=None, **kwargs):

        data = {
            "pharmacy": self.pharmacy1,
            "recipient": recipient or self.owner,
            "notification_type": "system",
            "title": "Test Notification",
            "message": "This is a test notification.",
        }

        data.update(kwargs)

        return Notification.objects.create(**data)

    def authenticate(self, user):

        self.client.force_authenticate(user=user)

    # --------------------------------------------------
    # Notification creation tests
    # --------------------------------------------------

    def test_create_notification_successfully(self):

        notification = create_notification(
            self.pharmacy1,
            self.owner,
            "system",
            "System Alert",
            "Test message",
        )

        self.assertIsNotNone(notification)

        self.assertTrue(
            Notification.objects.filter(
                id=notification.id,
                pharmacy=self.pharmacy1,
                recipient=self.owner,
            ).exists()
        )

    def test_duplicate_notification_is_prevented(self):

        first = create_notification(
            self.pharmacy1,
            self.owner,
            "system",
            "Duplicate Test",
            "Same message",
        )

        second = create_notification(
            self.pharmacy1,
            self.owner,
            "system",
            "Duplicate Test",
            "Same message",
        )

        self.assertIsNotNone(first)
        self.assertIsNone(second)

        self.assertEqual(
            Notification.objects.filter(
                pharmacy=self.pharmacy1,
                recipient=self.owner,
                title="Duplicate Test",
            ).count(),
            1,
        )

    def test_wrong_pharmacy_recipient_is_rejected(self):

        with self.assertRaises(ValidationError):

            create_notification(
                self.pharmacy1,
                self.other_owner,
                "system",
                "Invalid Recipient",
                "Test message",
            )

    def test_platform_admin_cannot_be_recipient(self):

        with self.assertRaises(ValidationError):

            create_notification(
                self.pharmacy1,
                self.platform_admin,
                "system",
                "Invalid Recipient",
                "Test message",
            )

    def test_inactive_recipient_is_rejected(self):

        self.owner.is_active = False
        self.owner.save()

        with self.assertRaises(ValidationError):

            create_notification(
                self.pharmacy1,
                self.owner,
                "system",
                "Inactive Recipient",
                "Test message",
            )

    def test_unapproved_pharmacy_generates_no_notification(self):

        self.pharmacy1.status = "pending"
        self.pharmacy1.save()

        result = create_notification(
            self.pharmacy1,
            self.owner,
            "system",
            "Pending Pharmacy",
            "Test message",
        )

        self.assertIsNone(result)
        self.assertEqual(Notification.objects.count(), 0)

    # --------------------------------------------------
    # Automatic notification generation tests
    # --------------------------------------------------

    def test_low_stock_notification_is_generated(self):

        self.create_batch(
            self.medicine,
            quantity=5,
        )

        generate_pharmacy_notifications(self.pharmacy1)

        self.assertTrue(
            Notification.objects.filter(
                pharmacy=self.pharmacy1,
                notification_type="low_stock",
                recipient=self.owner,
            ).exists()
        )

    def test_expired_batch_notification_is_generated(self):

        self.create_batch(
            self.medicine,
            batch_number="EXPIRED-001",
            expiry_date=date.today() - timedelta(days=5),
            quantity=10,
        )

        generate_pharmacy_notifications(self.pharmacy1)

        self.assertTrue(
            Notification.objects.filter(
                pharmacy=self.pharmacy1,
                notification_type="expiry",
                recipient=self.owner,
            ).exists()
        )

    def test_expiring_soon_notification_is_generated(self):

        self.create_batch(
            self.medicine,
            batch_number="EXPIRING-001",
            expiry_date=date.today() + timedelta(days=10),
            quantity=10,
        )

        generate_pharmacy_notifications(self.pharmacy1)

        self.assertTrue(
            Notification.objects.filter(
                pharmacy=self.pharmacy1,
                notification_type="expiring_soon",
                recipient=self.owner,
            ).exists()
        )

    def test_archived_medicine_is_excluded(self):

        self.medicine.is_active = False
        self.medicine.save()

        self.create_batch(
            self.medicine,
            quantity=5,
        )

        generate_pharmacy_notifications(self.pharmacy1)

        self.assertEqual(Notification.objects.count(), 0)

    def test_inactive_batch_is_excluded_from_stock_calculation(self):

        self.create_batch(
            self.medicine,
            quantity=5,
            is_active=False,
        )

        generate_pharmacy_notifications(self.pharmacy1)

        notification = Notification.objects.filter(
            notification_type="low_stock",
            recipient=self.owner,
        ).first()

        self.assertIsNotNone(notification)
        self.assertIn("stock is 0", notification.message)

    def test_expired_batch_is_excluded_from_low_stock_calculation(self):

        self.create_batch(
            self.medicine,
            quantity=100,
            expiry_date=date.today() - timedelta(days=5),
        )

        generate_pharmacy_notifications(self.pharmacy1)

        self.assertTrue(
            Notification.objects.filter(
                notification_type="low_stock",
                recipient=self.owner,
            ).exists()
        )

    def test_inactive_pharmacy_generates_no_notifications(self):

        self.pharmacy1.is_active = False
        self.pharmacy1.save()

        self.create_batch(self.medicine, quantity=5)

        generate_pharmacy_notifications(self.pharmacy1)

        self.assertEqual(Notification.objects.count(), 0)

    def test_only_pharmacy_staff_receive_notifications(self):

        self.create_batch(self.medicine, quantity=5)

        generate_pharmacy_notifications(self.pharmacy1)

        recipients = set(
            Notification.objects.filter(
                notification_type="low_stock"
            ).values_list("recipient_id", flat=True)
        )

        expected = {
            self.owner.id,
            self.manager.id,
            self.pharmacist.id,
            self.cashier.id,
            self.inventory_manager.id,
            self.accountant.id,
        }

        self.assertEqual(recipients, expected)

    # --------------------------------------------------
    # Notification API tests
    # --------------------------------------------------

    def test_owner_can_list_own_notifications(self):

        notification = self.create_test_notification()

        self.authenticate(self.owner)

        response = self.client.get(self.notification_url)

        self.assertEqual(response.status_code, 200)

        returned_ids = [
            item["id"] for item in response.data
        ]

        self.assertIn(notification.id, returned_ids)

    def test_other_pharmacy_cannot_access_notification(self):

        notification = self.create_test_notification()

        self.authenticate(self.other_owner)

        response = self.client.get(
            reverse(
                "notification-detail",
                kwargs={"pk": notification.id},
            )
        )

        self.assertEqual(response.status_code, 404)

    def test_user_cannot_access_another_users_notification(self):

        notification = self.create_test_notification(
            recipient=self.owner,
        )

        self.authenticate(self.manager)

        response = self.client.get(
            reverse(
                "notification-detail",
                kwargs={"pk": notification.id},
            )
        )

        self.assertEqual(response.status_code, 404)

    def test_user_can_mark_notification_as_read(self):

        notification = self.create_test_notification()

        self.authenticate(self.owner)

        response = self.client.patch(
            reverse(
                "notification-detail",
                kwargs={"pk": notification.id},
            ),
            {"is_read": True},
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        notification.refresh_from_db()

        self.assertTrue(notification.is_read)

    def test_user_cannot_change_notification_title(self):

        notification = self.create_test_notification()

        self.authenticate(self.owner)

        response = self.client.patch(
            reverse(
                "notification-detail",
                kwargs={"pk": notification.id},
            ),
            {"title": "Modified Title"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        notification.refresh_from_db()

        self.assertEqual(
            notification.title,
            "Test Notification",
        )

    def test_notification_delete_is_not_allowed(self):

        notification = self.create_test_notification()

        self.authenticate(self.owner)

        response = self.client.delete(
            reverse(
                "notification-detail",
                kwargs={"pk": notification.id},
            )
        )

        self.assertEqual(response.status_code, 405)

        self.assertTrue(
            Notification.objects.filter(
                id=notification.id
            ).exists()
        )

    def test_platform_admin_cannot_access_notifications(self):

        self.authenticate(self.platform_admin)

        response = self.client.get(self.notification_url)

        self.assertNotEqual(response.status_code, 200)

    # --------------------------------------------------
    # Database deletion protection tests
    # --------------------------------------------------

    def test_pharmacy_cannot_be_deleted_with_notifications(self):

        self.create_test_notification()

        with self.assertRaises(ProtectedError):
            self.pharmacy1.delete()

        self.assertTrue(
            Pharmacy.objects.filter(
                pk=self.pharmacy1.pk
            ).exists()
        )

        self.assertTrue(
            Notification.objects.filter(
                pharmacy=self.pharmacy1
            ).exists()
        )

    def test_user_cannot_be_deleted_with_notifications(self):

        self.create_test_notification()

        with self.assertRaises(ProtectedError):
            self.owner.delete()

        self.assertTrue(
            User.objects.filter(
                pk=self.owner.pk
            ).exists()
        )

        self.assertTrue(
            Notification.objects.filter(
                recipient=self.owner
            ).exists()
        )

    # --------------------------------------------------
    # Admin protection tests
    # --------------------------------------------------

    def test_notification_admin_is_read_only(self):

        model_admin = admin.site._registry[Notification]

        request = type(
            "Request",
            (),
            {"user": self.owner},
        )()

        self.assertFalse(
            model_admin.has_add_permission(request)
        )

        self.assertFalse(
            model_admin.has_change_permission(request)
        )

        self.assertFalse(
            model_admin.has_delete_permission(request)
        )


# ======================================================
# PostgreSQL concurrency tests
# ======================================================

class NotificationConcurrencyTests(TransactionTestCase):
    """
    Verify that concurrent notification creation for the
    same recipient does not create duplicate records.

    This test requires a database that supports
    SELECT FOR UPDATE, such as PostgreSQL.
    """

    reset_sequences = True

    def setUp(self):

        self.pharmacy = Pharmacy.objects.create(
            name="Concurrency Pharmacy",
            owner_name="Concurrency Owner",
            email="concurrency@test.com",
            phone="01733333333",
            address="Dhaka",
            status="approved",
            is_verified=True,
            is_active=True,
        )

        self.recipient = User.objects.create_user(
            username="concurrency_owner",
            password="TestPassword123!",
            role="pharmacy_owner",
            pharmacy=self.pharmacy,
        )

    @skipUnlessDBFeature("has_select_for_update")
    def test_concurrent_duplicate_notification_is_prevented(self):

        barrier = Barrier(2)

        notification_data = {
            "notification_type": "system",
            "title": "Concurrent Notification",
            "message": "Same notification from two threads.",
        }

        pharmacy_id = self.pharmacy.pk
        recipient_id = self.recipient.pk

        def create_from_separate_connection():

            close_old_connections()

            try:

                pharmacy = Pharmacy.objects.get(
                    pk=pharmacy_id
                )

                recipient = User.objects.get(
                    pk=recipient_id
                )

                # Start both workers at approximately the same time.
                barrier.wait(timeout=15)

                result = create_notification(
                    pharmacy=pharmacy,
                    recipient=recipient,
                    **notification_data,
                )

                return result is not None

            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=2) as executor:

            futures = [
                executor.submit(create_from_separate_connection)
                for _ in range(2)
            ]

            results = [
                future.result(timeout=30)
                for future in futures
            ]

        self.assertEqual(
            sum(results),
            1,
            "Exactly one concurrent request should create a notification.",
        )

        self.assertEqual(
            Notification.objects.filter(
                pharmacy_id=pharmacy_id,
                recipient_id=recipient_id,
                notification_type="system",
                title=notification_data["title"],
                message=notification_data["message"],
            ).count(),
            1,
            "Concurrent requests must not create duplicate notifications.",
        )
