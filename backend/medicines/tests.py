
from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.urls import reverse
from django.test import TestCase

from rest_framework.test import APIClient

from pharmacy.models import Pharmacy
from .models import Medicine, MedicineBatch


User = get_user_model()


class MedicineModuleTests(TestCase):

    def test_existing_batch_cannot_be_reassigned_to_another_medicine(self):

        second_medicine = self.create_medicine(
            self.pharmacy1,
            name="Second Medicine",
        )

        batch = self.create_batch(self.medicine)

        self.authenticate(self.owner)

        response = self.client.patch(
            reverse(
                "medicine-batch-detail",
                kwargs={"pk": batch.id}
            ),
            {"medicine": second_medicine.id},
            format="json",
        )

        self.assertEqual(response.status_code, 400)

        batch.refresh_from_db()
        self.assertEqual(batch.medicine_id, self.medicine.id)


    def test_archived_medicine_batch_cannot_be_restored(self):

        batch = self.create_batch(
            self.medicine,
            is_active=False,
        )

        self.medicine.is_active = False
        self.medicine.save()

        self.authenticate(self.owner)

        response = self.client.patch(
            reverse(
                "medicine-batch-detail",
                kwargs={"pk": batch.id}
            ),
            {"is_active": True},
            format="json",
        )

        self.assertEqual(response.status_code, 400)

        batch.refresh_from_db()
        self.assertFalse(batch.is_active)


    def test_other_pharmacy_cannot_update_batch(self):

        batch = self.create_batch(self.medicine)

        self.authenticate(self.other_owner)

        response = self.client.patch(
            reverse(
                "medicine-batch-detail",
                kwargs={"pk": batch.id}
            ),
            {"quantity": 50},
            format="json",
        )

        self.assertEqual(response.status_code, 404)

        batch.refresh_from_db()
        self.assertEqual(batch.quantity, 100)


    def test_inventory_manager_can_update_batch(self):

        batch = self.create_batch(self.medicine)

        self.authenticate(self.inventory_manager)

        response = self.client.patch(
            reverse(
                "medicine-batch-detail",
                kwargs={"pk": batch.id}
            ),
            {"quantity": 150},
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        batch.refresh_from_db()
        self.assertEqual(batch.quantity, 150)


    def setUp(self):

        self.client = APIClient()

        # Approved pharmacy 1
        self.pharmacy1 = Pharmacy.objects.create(
            name="Test Pharmacy One",
            owner_name="Owner One",
            email="owner1@test.com",
            phone="01711111111",
            address="Dhaka",
            status="approved",
            is_verified=True,
            is_active=True,
        )

        # Approved pharmacy 2
        self.pharmacy2 = Pharmacy.objects.create(
            name="Test Pharmacy Two",
            owner_name="Owner Two",
            email="owner2@test.com",
            phone="01722222222",
            address="Dhaka",
            status="approved",
            is_verified=True,
            is_active=True,
        )

        self.owner = self.create_user(
            "owner1",
            "pharmacy_owner",
            self.pharmacy1
        )

        self.manager = self.create_user(
            "manager1",
            "manager",
            self.pharmacy1
        )

        self.inventory_manager = self.create_user(
            "inventory1",
            "inventory_manager",
            self.pharmacy1
        )

        self.pharmacist = self.create_user(
            "pharmacist1",
            "pharmacist",
            self.pharmacy1
        )

        self.cashier = self.create_user(
            "cashier1",
            "cashier",
            self.pharmacy1
        )

        self.accountant = self.create_user(
            "accountant1",
            "accountant",
            self.pharmacy1
        )

        self.other_owner = self.create_user(
            "owner2",
            "pharmacy_owner",
            self.pharmacy2
        )

        self.platform_admin = self.create_user(
            "platformadmin",
            "platform_admin",
            None
        )

        self.medicine = self.create_medicine(self.pharmacy1)

        self.medicine_url = reverse("medicine-list")
        self.batch_url = reverse("medicine-batch-list")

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
            "expiry_date": date(2027, 1, 1),
            "quantity": 100,
            "purchase_price": 1.00,
            "selling_price": 1.50,
        }

        data.update(kwargs)

        return MedicineBatch.objects.create(**data)

    def authenticate(self, user):

        self.client.force_authenticate(user=user)

    # --------------------------------------------------
    # Medicine API tests
    # --------------------------------------------------

    def test_owner_can_create_medicine(self):

        self.authenticate(self.owner)

        response = self.client.post(
            self.medicine_url,
            {
                "name": "New Medicine",
                "generic_name": "Generic Name",
                "brand_name": "Test Brand",
                "category": "Tablet",
                "unit_price": "10.00",
                "reorder_level": 15,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)

        medicine = Medicine.objects.get(name="New Medicine")

        self.assertEqual(
            medicine.pharmacy_id,
            self.pharmacy1.id
        )

    def test_pharmacist_cannot_create_medicine(self):

        self.authenticate(self.pharmacist)

        response = self.client.post(
            self.medicine_url,
            {
                "name": "Unauthorized Medicine",
                "generic_name": "Generic",
                "brand_name": "Brand",
                "category": "Tablet",
                "unit_price": "10.00",
                "reorder_level": 10,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 403)

    def test_accountant_can_view_medicines(self):

        self.authenticate(self.accountant)

        response = self.client.get(self.medicine_url)

        self.assertEqual(response.status_code, 200)

    def test_accountant_cannot_create_medicine(self):

        self.authenticate(self.accountant)

        response = self.client.post(
            self.medicine_url,
            {
                "name": "Accountant Unauthorized Medicine",
                "generic_name": "Generic",
                "brand_name": "Brand",
                "category": "Tablet",
                "unit_price": "10.00",
                "reorder_level": 10,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 403)

    def test_owner_can_archive_medicine(self):

        self.authenticate(self.owner)

        response = self.client.patch(
            reverse(
                "medicine-detail",
                kwargs={"pk": self.medicine.id}
            ),
            {"is_active": False},
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        self.medicine.refresh_from_db()

        self.assertFalse(self.medicine.is_active)

    def test_owner_can_restore_archived_medicine(self):

        self.medicine.is_active = False
        self.medicine.save()

        self.authenticate(self.owner)

        response = self.client.patch(
            reverse(
                "medicine-detail",
                kwargs={"pk": self.medicine.id}
            ),
            {"is_active": True},
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        self.medicine.refresh_from_db()

        self.assertTrue(self.medicine.is_active)

    def test_archived_medicine_not_in_list(self):

        self.medicine.is_active = False
        self.medicine.save()

        self.authenticate(self.owner)

        response = self.client.get(self.medicine_url)

        self.assertEqual(response.status_code, 200)

        returned_ids = [
            item["id"] for item in response.data
        ]

        self.assertNotIn(self.medicine.id, returned_ids)

    def test_medicine_delete_is_blocked(self):

        self.authenticate(self.owner)

        response = self.client.delete(
            reverse(
                "medicine-detail",
                kwargs={"pk": self.medicine.id}
            )
        )

        self.assertEqual(response.status_code, 403)

        self.assertTrue(
            Medicine.objects.filter(
                id=self.medicine.id
            ).exists()
        )

    def test_other_pharmacy_cannot_access_medicine(self):

        self.authenticate(self.other_owner)

        response = self.client.get(
            reverse(
                "medicine-detail",
                kwargs={"pk": self.medicine.id}
            )
        )

        self.assertEqual(response.status_code, 404)

    def test_negative_medicine_price_is_rejected(self):

        self.authenticate(self.owner)

        response = self.client.post(
            self.medicine_url,
            {
                "name": "Negative Price Medicine",
                "generic_name": "Generic",
                "brand_name": "Brand",
                "category": "Tablet",
                "unit_price": "-10.00",
                "reorder_level": 10,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    # --------------------------------------------------
    # Medicine Batch API tests
    # --------------------------------------------------

    def test_owner_can_create_batch(self):

        self.authenticate(self.owner)

        response = self.client.post(
            self.batch_url,
            {
                "medicine": self.medicine.id,
                "batch_number": "NEW-BATCH-001",
                "manufacturing_date": "2025-01-01",
                "expiry_date": "2027-01-01",
                "quantity": 100,
                "purchase_price": "1.00",
                "selling_price": "1.50",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)

        self.assertTrue(
            MedicineBatch.objects.filter(
                medicine=self.medicine,
                batch_number="NEW-BATCH-001",
            ).exists()
        )


    def test_accountant_can_view_batches(self):

        self.authenticate(self.accountant)

        response = self.client.get(self.batch_url)

        self.assertEqual(response.status_code, 200)

    def test_accountant_cannot_create_batch(self):

        self.authenticate(self.accountant)

        response = self.client.post(
            self.batch_url,
            {
                "medicine": self.medicine.id,
                "batch_number": "ACCOUNTANT-UNAUTHORIZED-001",
                "manufacturing_date": "2026-01-01",
                "expiry_date": "2027-01-01",
                "quantity": 50,
                "purchase_price": "1.00",
                "selling_price": "1.50",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 403)


    def test_zero_batch_quantity_is_allowed(self):

        self.authenticate(self.owner)

        response = self.client.post(
            self.batch_url,
            {
                "medicine": self.medicine.id,
                "batch_number": "ZERO-STOCK-001",
                "manufacturing_date": "2025-01-01",
                "expiry_date": "2027-01-01",
                "quantity": 0,
                "purchase_price": "1.00",
                "selling_price": "1.50",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)

    def test_batch_for_other_pharmacy_is_rejected(self):

        other_medicine = self.create_medicine(
            self.pharmacy2,
            name="Other Pharmacy Medicine",
        )

        self.authenticate(self.owner)

        response = self.client.post(
            self.batch_url,
            {
                "medicine": other_medicine.id,
                "batch_number": "FOREIGN-BATCH",
                "manufacturing_date": "2025-01-01",
                "expiry_date": "2027-01-01",
                "quantity": 50,
                "purchase_price": "1.00",
                "selling_price": "1.50",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_batch_for_archived_medicine_is_rejected(self):

        self.medicine.is_active = False
        self.medicine.save()

        self.authenticate(self.owner)

        response = self.client.post(
            self.batch_url,
            {
                "medicine": self.medicine.id,
                "batch_number": "ARCHIVED-MEDICINE-BATCH",
                "manufacturing_date": "2025-01-01",
                "expiry_date": "2027-01-01",
                "quantity": 50,
                "purchase_price": "1.00",
                "selling_price": "1.50",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_invalid_batch_dates_are_rejected(self):

        self.authenticate(self.owner)

        response = self.client.post(
            self.batch_url,
            {
                "medicine": self.medicine.id,
                "batch_number": "INVALID-DATE",
                "manufacturing_date": "2027-01-01",
                "expiry_date": "2026-01-01",
                "quantity": 50,
                "purchase_price": "1.00",
                "selling_price": "1.50",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_selling_price_lower_than_purchase_price_is_rejected(self):

        self.authenticate(self.owner)

        response = self.client.post(
            self.batch_url,
            {
                "medicine": self.medicine.id,
                "batch_number": "INVALID-PRICE",
                "manufacturing_date": "2025-01-01",
                "expiry_date": "2027-01-01",
                "quantity": 50,
                "purchase_price": "10.00",
                "selling_price": "5.00",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_batch_delete_is_blocked(self):

        batch = self.create_batch(self.medicine)

        self.authenticate(self.owner)

        response = self.client.delete(
            reverse(
                "medicine-batch-detail",
                kwargs={"pk": batch.id}
            )
        )

        self.assertEqual(response.status_code, 403)

        self.assertTrue(
            MedicineBatch.objects.filter(
                id=batch.id
            ).exists()
        )

    def test_archived_batch_not_in_list(self):

        batch = self.create_batch(
            self.medicine,
            batch_number="ARCHIVED-BATCH",
            is_active=False,
        )

        self.authenticate(self.owner)

        response = self.client.get(self.batch_url)

        self.assertEqual(response.status_code, 200)

        returned_ids = [
            item["id"] for item in response.data
        ]

        self.assertNotIn(batch.id, returned_ids)

    def test_other_pharmacy_cannot_access_batch(self):

        batch = self.create_batch(self.medicine)

        self.authenticate(self.other_owner)

        response = self.client.get(
            reverse(
                "medicine-batch-detail",
                kwargs={"pk": batch.id}
            )
        )

        self.assertEqual(response.status_code, 404)

    # --------------------------------------------------
    # Alert API tests
    # --------------------------------------------------

    def test_low_stock_alert_uses_active_stock(self):

        self.create_batch(
            self.medicine,
            batch_number="LOW-STOCK-ACTIVE",
            quantity=5,
        )

        self.authenticate(self.owner)

        response = self.client.get(
            reverse("low-stock-alerts")
        )

        self.assertEqual(response.status_code, 200)

        self.assertTrue(
            any(
                item["medicine_name"] == self.medicine.name
                and item["current_stock"] == 5
                for item in response.data
            )
        )

    def test_archived_batch_excluded_from_low_stock(self):

        self.create_batch(
            self.medicine,
            batch_number="ARCHIVED-LOW-STOCK",
            quantity=100,
            is_active=False,
        )

        self.authenticate(self.owner)

        response = self.client.get(
            reverse("low-stock-alerts")
        )

        self.assertEqual(response.status_code, 200)

        medicine_alert = next(
            (
                item for item in response.data
                if item["medicine_name"] == self.medicine.name
            ),
            None,
        )

        self.assertIsNotNone(medicine_alert)
        self.assertEqual(medicine_alert["current_stock"], 0)

    def test_expiry_alert_excludes_archived_batch(self):

        batch = self.create_batch(
            self.medicine,
            batch_number="ARCHIVED-EXPIRY",
            expiry_date=date.today() - timedelta(days=5),
            is_active=False,
        )

        self.authenticate(self.owner)

        response = self.client.get(
            reverse("expiry-alerts")
        )

        self.assertEqual(response.status_code, 200)

        batch_numbers = [
            item["batch_number"] for item in response.data
        ]

        self.assertNotIn(batch.batch_number, batch_numbers)

    def test_platform_admin_cannot_access_medicines(self):

        self.authenticate(self.platform_admin)

        response = self.client.get(self.medicine_url)

        self.assertEqual(response.status_code, 403)
