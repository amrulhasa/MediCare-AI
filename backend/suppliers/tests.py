
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from django.test import TestCase, TransactionTestCase
from django.contrib.auth import get_user_model
from django.db import (
    IntegrityError,
    transaction,
    close_old_connections,
)
from django.db.models.deletion import ProtectedError
from django.urls import reverse

from rest_framework.test import APIClient

from pharmacy.models import Pharmacy
from suppliers.models import Supplier
from purchases.models import Purchase


User = get_user_model()


# =====================================================
# SUPPLIER MODULE TESTS
# =====================================================

class SupplierModuleTests(TestCase):

    def setUp(self):

        self.client = APIClient()

        # Approved pharmacies
        self.pharmacy1 = Pharmacy.objects.create(
            name="Supplier Test Pharmacy 1",
            owner_name="Owner One",
            email="supplier1@test.com",
            phone="01710000001",
            address="Dhaka",
            status="approved",
            is_verified=True,
            is_active=True,
        )

        self.pharmacy2 = Pharmacy.objects.create(
            name="Supplier Test Pharmacy 2",
            owner_name="Owner Two",
            email="supplier2@test.com",
            phone="01710000002",
            address="Dhaka",
            status="approved",
            is_verified=True,
            is_active=True,
        )

        # Pharmacy 1 users
        self.owner = User.objects.create_user(
            username="supplier_owner",
            password="TestPassword123!",
            role="pharmacy_owner",
            pharmacy=self.pharmacy1,
        )

        self.manager = User.objects.create_user(
            username="supplier_manager",
            password="TestPassword123!",
            role="manager",
            pharmacy=self.pharmacy1,
        )

        self.inventory_manager = User.objects.create_user(
            username="supplier_inventory",
            password="TestPassword123!",
            role="inventory_manager",
            pharmacy=self.pharmacy1,
        )

        self.pharmacist = User.objects.create_user(
            username="supplier_pharmacist",
            password="TestPassword123!",
            role="pharmacist",
            pharmacy=self.pharmacy1,
        )

        self.cashier = User.objects.create_user(
            username="supplier_cashier",
            password="TestPassword123!",
            role="cashier",
            pharmacy=self.pharmacy1,
        )

        self.accountant = User.objects.create_user(
            username="supplier_accountant",
            password="TestPassword123!",
            role="accountant",
            pharmacy=self.pharmacy1,
        )

        self.platform_admin = User.objects.create_user(
            username="supplier_platform_admin",
            password="TestPassword123!",
            role="platform_admin",
            pharmacy=None,
        )

        self.other_owner = User.objects.create_user(
            username="supplier_other_owner",
            password="TestPassword123!",
            role="pharmacy_owner",
            pharmacy=self.pharmacy2,
        )

        # Existing supplier
        self.supplier = Supplier.objects.create(
            pharmacy=self.pharmacy1,
            name="Test Supplier",
            contact_person="Test Contact",
            phone="01810000001",
            email="supplier@example.com",
            address="Dhaka",
        )

        self.list_url = reverse("supplier-list")

    def authenticate(self, user):
        self.client.force_authenticate(user=user)

    def create_supplier(self, pharmacy, phone="01810000002"):
        return Supplier.objects.create(
            pharmacy=pharmacy,
            name="Another Supplier",
            phone=phone,
        )

    # -----------------------------------------
    # CREATE TESTS
    # -----------------------------------------

    def test_owner_can_create_supplier(self):

        self.authenticate(self.owner)

        response = self.client.post(
            self.list_url,
            {
                "name": "New Supplier",
                "phone": "01820000001",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)

        supplier = Supplier.objects.get(
            phone="01820000001",
            pharmacy=self.pharmacy1,
        )

        self.assertEqual(supplier.name, "New Supplier")

    def test_manager_can_create_supplier(self):

        self.authenticate(self.manager)

        response = self.client.post(
            self.list_url,
            {
                "name": "Manager Supplier",
                "phone": "01820000002",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)

    def test_inventory_manager_can_create_supplier(self):

        self.authenticate(self.inventory_manager)

        response = self.client.post(
            self.list_url,
            {
                "name": "Inventory Supplier",
                "phone": "01820000003",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)

    # -----------------------------------------
    # ROLE PERMISSION TESTS
    # -----------------------------------------

    def test_pharmacist_cannot_create_supplier(self):

        self.authenticate(self.pharmacist)

        response = self.client.post(
            self.list_url,
            {
                "name": "Unauthorized Supplier",
                "phone": "01830000001",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 403)

    def test_cashier_cannot_create_supplier(self):

        self.authenticate(self.cashier)

        response = self.client.post(
            self.list_url,
            {
                "name": "Cashier Supplier",
                "phone": "01830000002",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 403)

    def test_accountant_cannot_access_suppliers(self):

        self.authenticate(self.accountant)

        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, 403)

    def test_platform_admin_cannot_access_suppliers(self):

        self.authenticate(self.platform_admin)

        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, 403)

    def test_unauthenticated_user_cannot_access_suppliers(self):

        response = self.client.get(self.list_url)

        self.assertIn(response.status_code, [401, 403])

    # -----------------------------------------
    # TENANT ISOLATION TESTS
    # -----------------------------------------

    def test_supplier_list_only_returns_own_pharmacy_data(self):

        other_supplier = self.create_supplier(
            self.pharmacy2,
            phone="01840000001",
        )

        self.authenticate(self.owner)

        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, 200)

        data = response.data

        if isinstance(data, dict):
            data = data["results"]

        supplier_ids = [item["id"] for item in data]

        self.assertIn(self.supplier.id, supplier_ids)
        self.assertNotIn(other_supplier.id, supplier_ids)

    def test_other_pharmacy_supplier_detail_returns_404(self):

        other_supplier = self.create_supplier(
            self.pharmacy2,
            phone="01840000002",
        )

        self.authenticate(self.owner)

        response = self.client.get(
            reverse(
                "supplier-detail",
                kwargs={"pk": other_supplier.id},
            )
        )

        self.assertEqual(response.status_code, 404)

    def test_other_pharmacy_cannot_update_supplier(self):

        other_supplier = self.create_supplier(
            self.pharmacy2,
            phone="01840000003",
        )

        self.authenticate(self.owner)

        response = self.client.patch(
            reverse(
                "supplier-detail",
                kwargs={"pk": other_supplier.id},
            ),
            {"name": "Unauthorized Update"},
            format="json",
        )

        self.assertEqual(response.status_code, 404)

        other_supplier.refresh_from_db()

        self.assertEqual(
            other_supplier.name,
            "Another Supplier",
        )

    # -----------------------------------------
    # PHONE VALIDATION TESTS
    # -----------------------------------------

    def test_duplicate_phone_rejected_in_same_pharmacy(self):

        self.authenticate(self.owner)

        response = self.client.post(
            self.list_url,
            {
                "name": "Duplicate Supplier",
                "phone": self.supplier.phone,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)

        self.assertIn("phone", response.data)

    def test_same_phone_allowed_in_different_pharmacies(self):

        self.authenticate(self.other_owner)

        response = self.client.post(
            self.list_url,
            {
                "name": "Other Pharmacy Supplier",
                "phone": self.supplier.phone,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)

        self.assertTrue(
            Supplier.objects.filter(
                pharmacy=self.pharmacy2,
                phone=self.supplier.phone,
            ).exists()
        )

    def test_supplier_can_keep_own_phone_during_update(self):

        self.authenticate(self.owner)

        response = self.client.patch(
            reverse(
                "supplier-detail",
                kwargs={"pk": self.supplier.id},
            ),
            {"name": "Updated Supplier"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        self.supplier.refresh_from_db()

        self.assertEqual(
            self.supplier.name,
            "Updated Supplier",
        )

    def test_database_rejects_duplicate_phone_same_pharmacy(self):

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Supplier.objects.create(
                    pharmacy=self.pharmacy1,
                    name="Database Duplicate Supplier",
                    phone=self.supplier.phone,
                )

        self.assertEqual(
            Supplier.objects.filter(
                pharmacy=self.pharmacy1,
                phone=self.supplier.phone,
            ).count(),
            1,
        )

    # -----------------------------------------
    # UPDATE PERMISSION TESTS
    # -----------------------------------------

    def test_inventory_manager_can_update_supplier(self):

        self.authenticate(self.inventory_manager)

        response = self.client.patch(
            reverse(
                "supplier-detail",
                kwargs={"pk": self.supplier.id},
            ),
            {"name": "Inventory Updated Supplier"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)

    # -----------------------------------------
    # DELETE PROTECTION TESTS
    # -----------------------------------------

    def test_supplier_api_delete_is_blocked(self):

        self.authenticate(self.owner)

        response = self.client.delete(
            reverse(
                "supplier-detail",
                kwargs={"pk": self.supplier.id},
            )
        )

        self.assertEqual(response.status_code, 403)

        self.assertTrue(
            Supplier.objects.filter(pk=self.supplier.pk).exists()
        )

    def test_purchase_linked_supplier_cannot_be_deleted(self):

        Purchase.objects.create(
            pharmacy=self.pharmacy1,
            supplier=self.supplier,
            purchased_by=self.owner,
            invoice_number="SUPPLIER-PROTECT-001",
        )

        with self.assertRaises(ProtectedError):
            self.supplier.delete()

        self.assertTrue(
            Supplier.objects.filter(pk=self.supplier.pk).exists()
        )


# =====================================================
# SUPPLIER CONCURRENCY TESTS
# =====================================================

class SupplierConcurrencyTests(TransactionTestCase):

    reset_sequences = True

    def setUp(self):

        self.pharmacy = Pharmacy.objects.create(
            name="Supplier Concurrency Pharmacy",
            owner_name="Concurrency Owner",
            email="concurrency@test.com",
            phone="01719999999",
            address="Dhaka",
            status="approved",
            is_verified=True,
            is_active=True,
        )

        self.user = User.objects.create_user(
            username="supplier_concurrency_owner",
            password="TestPassword123!",
            role="pharmacy_owner",
            pharmacy=self.pharmacy,
        )

        self.list_url = reverse("supplier-list")

    def test_concurrent_duplicate_supplier_requests(self):

        barrier = Barrier(2)
        user_id = self.user.pk
        list_url = self.list_url

        def create_supplier_request():

            close_old_connections()

            try:
                user = User.objects.get(pk=user_id)

                client = APIClient()
                client.force_authenticate(user=user)

                barrier.wait(timeout=15)

                response = client.post(
                    list_url,
                    {
                        "name": "Concurrent Supplier",
                        "phone": "01910000001",
                    },
                    format="json",
                )

                return response.status_code

            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=2) as executor:

            futures = [
                executor.submit(create_supplier_request)
                for _ in range(2)
            ]

            statuses = [
                future.result(timeout=30)
                for future in futures
            ]

        self.assertCountEqual(statuses, [201, 400])

        self.assertEqual(
            Supplier.objects.filter(
                pharmacy=self.pharmacy,
                phone="01910000001",
            ).count(),
            1,
        )
