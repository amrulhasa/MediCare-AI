
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from django.test import TestCase, TransactionTestCase
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction, close_old_connections
from django.urls import reverse

from rest_framework.test import APIClient

from pharmacy.models import Pharmacy
from customers.models import Customer


User = get_user_model()


# =====================================================
# CUSTOMER MODULE TESTS
# =====================================================

class CustomerModuleTests(TestCase):

    def setUp(self):

        self.client = APIClient()

        self.pharmacy1 = Pharmacy.objects.create(
            name="Customer Test Pharmacy 1",
            owner_name="Owner One",
            email="customer1@test.com",
            phone="01710000001",
            address="Dhaka",
            status="approved",
            is_verified=True,
            is_active=True,
        )

        self.pharmacy2 = Pharmacy.objects.create(
            name="Customer Test Pharmacy 2",
            owner_name="Owner Two",
            email="customer2@test.com",
            phone="01710000002",
            address="Dhaka",
            status="approved",
            is_verified=True,
            is_active=True,
        )

        # Pharmacy 1 users

        self.owner = User.objects.create_user(
            username="customer_owner",
            password="TestPassword123!",
            role="pharmacy_owner",
            pharmacy=self.pharmacy1,
        )

        self.manager = User.objects.create_user(
            username="customer_manager",
            password="TestPassword123!",
            role="manager",
            pharmacy=self.pharmacy1,
        )

        self.cashier = User.objects.create_user(
            username="customer_cashier",
            password="TestPassword123!",
            role="cashier",
            pharmacy=self.pharmacy1,
        )

        self.pharmacist = User.objects.create_user(
            username="customer_pharmacist",
            password="TestPassword123!",
            role="pharmacist",
            pharmacy=self.pharmacy1,
        )

        self.inventory_manager = User.objects.create_user(
            username="customer_inventory",
            password="TestPassword123!",
            role="inventory_manager",
            pharmacy=self.pharmacy1,
        )

        self.accountant = User.objects.create_user(
            username="customer_accountant",
            password="TestPassword123!",
            role="accountant",
            pharmacy=self.pharmacy1,
        )

        self.platform_admin = User.objects.create_user(
            username="customer_platform_admin",
            password="TestPassword123!",
            role="platform_admin",
            pharmacy=None,
        )

        self.other_owner = User.objects.create_user(
            username="customer_other_owner",
            password="TestPassword123!",
            role="pharmacy_owner",
            pharmacy=self.pharmacy2,
        )

        # Existing customer

        self.customer = Customer.objects.create(
            pharmacy=self.pharmacy1,
            name="Rahim Ahmed",
            phone="01810000001",
            email="rahim@example.com",
            address="Dhaka",
        )

        self.list_url = reverse("customer-list")

    # -------------------------------------------------
    # HELPER METHODS
    # -------------------------------------------------

    def authenticate(self, user):

        self.client.force_authenticate(user=user)

    def detail_url(self, customer):

        return reverse(
            "customer-detail",
            kwargs={"pk": customer.pk},
        )

    def archive_url(self, customer):

        return reverse(
            "customer-archive",
            kwargs={"pk": customer.pk},
        )

    def restore_url(self, customer):

        return reverse(
            "customer-restore",
            kwargs={"pk": customer.pk},
        )

    # -------------------------------------------------
    # CREATE TESTS
    # -------------------------------------------------

    def test_owner_can_create_customer(self):

        self.authenticate(self.owner)

        response = self.client.post(
            self.list_url,
            {
                "name": "New Customer",
                "phone": "01820000001",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)

        self.assertTrue(
            Customer.objects.filter(
                pharmacy=self.pharmacy1,
                phone="01820000001",
            ).exists()
        )

    def test_manager_can_create_customer(self):

        self.authenticate(self.manager)

        response = self.client.post(
            self.list_url,
            {
                "name": "Manager Customer",
                "phone": "01820000002",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)

    def test_cashier_can_create_customer(self):

        self.authenticate(self.cashier)

        response = self.client.post(
            self.list_url,
            {
                "name": "Cashier Customer",
                "phone": "01820000003",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)

    def test_pharmacist_cannot_create_customer(self):

        self.authenticate(self.pharmacist)

        response = self.client.post(
            self.list_url,
            {
                "name": "Unauthorized Customer",
                "phone": "01820000004",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 403)

    # -------------------------------------------------
    # ROLE PERMISSION TESTS
    # -------------------------------------------------

    def test_pharmacist_can_view_customers(self):

        self.authenticate(self.pharmacist)

        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, 200)

    def test_inventory_manager_cannot_access_customers(self):

        self.authenticate(self.inventory_manager)

        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, 403)

    def test_accountant_cannot_access_customers(self):

        self.authenticate(self.accountant)

        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, 403)

    def test_platform_admin_cannot_access_customers(self):

        self.authenticate(self.platform_admin)

        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, 403)

    def test_unauthenticated_user_cannot_access_customers(self):

        response = self.client.get(self.list_url)

        self.assertIn(response.status_code, [401, 403])

    # -------------------------------------------------
    # TENANT ISOLATION TESTS
    # -------------------------------------------------

    def test_customer_list_only_returns_own_pharmacy_data(self):

        other_customer = Customer.objects.create(
            pharmacy=self.pharmacy2,
            name="Other Pharmacy Customer",
            phone="01830000001",
        )

        self.authenticate(self.owner)

        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, 200)

        data = response.data

        if isinstance(data, dict):
            data = data["results"]

        customer_ids = [item["id"] for item in data]

        self.assertIn(self.customer.id, customer_ids)
        self.assertNotIn(other_customer.id, customer_ids)

    def test_other_pharmacy_customer_detail_returns_404(self):

        other_customer = Customer.objects.create(
            pharmacy=self.pharmacy2,
            name="Other Customer",
            phone="01830000002",
        )

        self.authenticate(self.owner)

        response = self.client.get(
            self.detail_url(other_customer)
        )

        self.assertEqual(response.status_code, 404)

    def test_other_pharmacy_customer_cannot_be_updated(self):

        other_customer = Customer.objects.create(
            pharmacy=self.pharmacy2,
            name="Other Customer",
            phone="01830000003",
        )

        self.authenticate(self.owner)

        response = self.client.patch(
            self.detail_url(other_customer),
            {"name": "Unauthorized Update"},
            format="json",
        )

        self.assertEqual(response.status_code, 404)

        other_customer.refresh_from_db()

        self.assertEqual(
            other_customer.name,
            "Other Customer",
        )

    def test_client_cannot_assign_another_pharmacy(self):

        self.authenticate(self.owner)

        response = self.client.post(
            self.list_url,
            {
                "name": "Tenant Test Customer",
                "phone": "01830000004",
                "pharmacy": self.pharmacy2.id,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)

        customer = Customer.objects.get(
            phone="01830000004"
        )

        self.assertEqual(
            customer.pharmacy_id,
            self.pharmacy1.id,
        )

    # -------------------------------------------------
    # PHONE VALIDATION TESTS
    # -------------------------------------------------

    def test_duplicate_phone_rejected_in_same_pharmacy(self):

        self.authenticate(self.owner)

        response = self.client.post(
            self.list_url,
            {
                "name": "Duplicate Customer",
                "phone": self.customer.phone,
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
                "name": "Other Pharmacy Customer",
                "phone": self.customer.phone,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)

    def test_customer_can_keep_own_phone_during_update(self):

        self.authenticate(self.owner)

        response = self.client.patch(
            self.detail_url(self.customer),
            {"name": "Updated Rahim"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        self.customer.refresh_from_db()

        self.assertEqual(
            self.customer.name,
            "Updated Rahim",
        )

    def test_database_rejects_duplicate_phone(self):

        with self.assertRaises(IntegrityError):

            with transaction.atomic():

                Customer.objects.create(
                    pharmacy=self.pharmacy1,
                    name="Database Duplicate",
                    phone=self.customer.phone,
                )

        self.assertEqual(
            Customer.objects.filter(
                pharmacy=self.pharmacy1,
                phone=self.customer.phone,
            ).count(),
            1,
        )

    # -------------------------------------------------
    # ARCHIVE TESTS
    # -------------------------------------------------

    def test_owner_can_archive_customer(self):

        self.authenticate(self.owner)

        response = self.client.post(
            self.archive_url(self.customer)
        )

        self.assertEqual(response.status_code, 200)

        self.customer.refresh_from_db()

        self.assertFalse(self.customer.is_active)

    def test_manager_can_archive_customer(self):

        self.authenticate(self.manager)

        response = self.client.post(
            self.archive_url(self.customer)
        )

        self.assertEqual(response.status_code, 200)

    def test_cashier_cannot_archive_customer(self):

        self.authenticate(self.cashier)

        response = self.client.post(
            self.archive_url(self.customer)
        )

        self.assertEqual(response.status_code, 403)

    def test_pharmacist_cannot_archive_customer(self):

        self.authenticate(self.pharmacist)

        response = self.client.post(
            self.archive_url(self.customer)
        )

        self.assertEqual(response.status_code, 403)

    def test_owner_can_view_archived_customers(self):

        self.customer.is_active = False
        self.customer.save()

        self.authenticate(self.owner)

        response = self.client.get(
            self.list_url,
            {"status": "archived"}
        )

        self.assertEqual(response.status_code, 200)

        data = response.data

        if isinstance(data, dict):
            data = data["results"]

        customer_ids = [item["id"] for item in data]

        self.assertIn(self.customer.id, customer_ids)

    def test_manager_can_view_archived_customers(self):

        self.customer.is_active = False
        self.customer.save()

        self.authenticate(self.manager)

        response = self.client.get(
            self.list_url,
            {"status": "archived"}
        )

        self.assertEqual(response.status_code, 200)

    def test_pharmacist_cannot_view_archived_customers(self):

        self.customer.is_active = False
        self.customer.save()

        self.authenticate(self.pharmacist)

        response = self.client.get(
            self.list_url,
            {"status": "archived"}
        )

        self.assertEqual(response.status_code, 403)

    def test_archived_customer_list_respects_tenant_isolation(self):

        self.customer.is_active = False
        self.customer.save()

        other_customer = Customer.objects.create(
            pharmacy=self.pharmacy2,
            name="Other Archived Customer",
            phone="01830000999",
            is_active=False,
        )

        self.authenticate(self.owner)

        response = self.client.get(
            self.list_url,
            {"status": "archived"}
        )

        self.assertEqual(response.status_code, 200)

        data = response.data

        if isinstance(data, dict):
            data = data["results"]

        customer_ids = [item["id"] for item in data]

        self.assertIn(self.customer.id, customer_ids)
        self.assertNotIn(other_customer.id, customer_ids)

    def test_archived_customer_detail_remains_accessible(self):

        self.customer.is_active = False
        self.customer.save()

        self.authenticate(self.owner)

        response = self.client.get(
            self.detail_url(self.customer)
        )

        self.assertEqual(response.status_code, 200)

    # -------------------------------------------------
    # RESTORE TESTS
    # -------------------------------------------------

    def test_owner_can_restore_customer(self):

        self.customer.is_active = False
        self.customer.save()

        self.authenticate(self.owner)

        response = self.client.post(
            self.restore_url(self.customer)
        )

        self.assertEqual(response.status_code, 200)

        self.customer.refresh_from_db()

        self.assertTrue(self.customer.is_active)

    def test_manager_can_restore_customer(self):

        self.customer.is_active = False
        self.customer.save()

        self.authenticate(self.manager)

        response = self.client.post(
            self.restore_url(self.customer)
        )

        self.assertEqual(response.status_code, 200)

    def test_cashier_cannot_restore_customer(self):

        self.customer.is_active = False
        self.customer.save()

        self.authenticate(self.cashier)

        response = self.client.post(
            self.restore_url(self.customer)
        )

        self.assertEqual(response.status_code, 403)

    # -------------------------------------------------
    # DELETE PROTECTION TESTS
    # -------------------------------------------------

    def test_customer_api_delete_is_blocked(self):

        self.authenticate(self.owner)

        response = self.client.delete(
            self.detail_url(self.customer)
        )

        self.assertEqual(response.status_code, 403)

        self.assertTrue(
            Customer.objects.filter(
                pk=self.customer.pk
            ).exists()
        )

    # -------------------------------------------------
    # ARCHIVE STATE TESTS
    # -------------------------------------------------

    def test_archived_customer_cannot_be_created_again_with_same_phone(self):

        self.customer.is_active = False
        self.customer.save()

        self.authenticate(self.owner)

        response = self.client.post(
            self.list_url,
            {
                "name": "Duplicate Archived Customer",
                "phone": self.customer.phone,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)


# =====================================================
# CUSTOMER CONCURRENCY TESTS
# =====================================================

class CustomerConcurrencyTests(TransactionTestCase):

    reset_sequences = True

    def setUp(self):

        self.pharmacy = Pharmacy.objects.create(
            name="Customer Concurrency Pharmacy",
            owner_name="Concurrency Owner",
            email="customer_concurrency@test.com",
            phone="01719999998",
            address="Dhaka",
            status="approved",
            is_verified=True,
            is_active=True,
        )

        self.user = User.objects.create_user(
            username="customer_concurrency_owner",
            password="TestPassword123!",
            role="pharmacy_owner",
            pharmacy=self.pharmacy,
        )

        self.list_url = reverse("customer-list")

    def test_concurrent_duplicate_customer_requests(self):

        barrier = Barrier(2)

        user_id = self.user.pk
        list_url = self.list_url

        def create_customer_request():

            close_old_connections()

            try:

                user = User.objects.get(pk=user_id)

                client = APIClient()
                client.force_authenticate(user=user)

                barrier.wait(timeout=15)

                response = client.post(
                    list_url,
                    {
                        "name": "Concurrent Customer",
                        "phone": "01910000001",
                    },
                    format="json",
                )

                return response.status_code

            finally:

                close_old_connections()

        with ThreadPoolExecutor(max_workers=2) as executor:

            futures = [
                executor.submit(create_customer_request)
                for _ in range(2)
            ]

            statuses = [
                future.result(timeout=30)
                for future in futures
            ]

        self.assertCountEqual(statuses, [201, 400])

        self.assertEqual(
            Customer.objects.filter(
                pharmacy=self.pharmacy,
                phone="01910000001",
            ).count(),
            1,
        )
