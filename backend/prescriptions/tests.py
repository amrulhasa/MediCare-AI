
import io
import json
import tempfile
from datetime import timedelta
from unittest.mock import patch

from PIL import Image

from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.utils import timezone

from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from pharmacy.models import Pharmacy
from customers.models import Customer

from .models import (
    Prescription,
    PrescriptionItem,
    PrescriptionRevision,
)


class PrescriptionAPITests(APITestCase):

    # =====================================
    # SETUP
    # =====================================

    def setUp(self):

        self.pharmacy1 = Pharmacy.objects.create(
            name="Test Pharmacy One",
            owner_name="Owner One",
            email="pharmacy1_test@example.com",
            phone="01711111111",
            address="Dhaka",
            status="approved",
            is_active=True,
        )

        self.pharmacy2 = Pharmacy.objects.create(
            name="Test Pharmacy Two",
            owner_name="Owner Two",
            email="pharmacy2_test@example.com",
            phone="01722222222",
            address="Dhaka",
            status="approved",
            is_active=True,
        )

        self.owner = self.create_user(
            "prescription_owner",
            "pharmacy_owner",
            self.pharmacy1,
        )

        self.manager = self.create_user(
            "prescription_manager",
            "manager",
            self.pharmacy1,
        )

        self.pharmacist = self.create_user(
            "prescription_pharmacist",
            "pharmacist",
            self.pharmacy1,
        )

        self.cashier = self.create_user(
            "prescription_cashier",
            "cashier",
            self.pharmacy1,
        )

        self.accountant = self.create_user(
            "prescription_accountant",
            "accountant",
            self.pharmacy1,
        )

        self.inventory_manager = self.create_user(
            "prescription_inventory",
            "inventory_manager",
            self.pharmacy1,
        )

        self.platform_admin = self.create_user(
            "prescription_platform_admin",
            "platform_admin",
            None,
        )

        self.other_owner = self.create_user(
            "prescription_other_owner",
            "pharmacy_owner",
            self.pharmacy2,
        )

        self.customer1 = Customer.objects.create(
            pharmacy=self.pharmacy1,
            name="Test Customer One",
            phone="01811111111",
        )

        self.customer2 = Customer.objects.create(
            pharmacy=self.pharmacy2,
            name="Test Customer Two",
            phone="01822222222",
        )

    # =====================================
    # HELPER METHODS
    # =====================================

    def create_user(self, username, role, pharmacy):

        return User.objects.create_user(
            username=username,
            password="TestPassword123!",
            role=role,
            pharmacy=pharmacy,
        )

    def valid_payload(self, customer=None):

        return {
            "customer": customer.pk if customer else self.customer1.pk,
            "doctor_name": "Dr. Test",
            "prescription_date": timezone.localdate().isoformat(),
            "notes": "Test prescription",
            "items": [
                {
                    "medicine_name": "Napa 500mg",
                    "dosage": "1+0+1",
                    "duration": "5 days",
                    "quantity": 10,
                    "instructions": "After meal",
                }
            ],
        }

    def create_existing_prescription(self):

        prescription = Prescription.objects.create(
            pharmacy=self.pharmacy2,
            customer=self.customer2,
            doctor_name="Dr. Existing",
            prescription_date=timezone.localdate(),
            created_by=self.other_owner,
        )

        PrescriptionItem.objects.create(
            prescription=prescription,
            medicine_name="Existing Medicine",
            dosage="1+0+1",
            quantity=5,
        )

        return prescription

    def make_test_image(self, image_format="PNG"):

        buffer = io.BytesIO()

        Image.new(
            "RGB",
            (20, 20),
            color="red",
        ).save(
            buffer,
            format=image_format,
        )

        extension = image_format.lower()

        return SimpleUploadedFile(
            f"test_image.{extension}",
            buffer.getvalue(),
            content_type=f"image/{extension}",
        )

    def create_prescription_as_owner(self):

        self.client.force_authenticate(user=self.owner)

        response = self.client.post(
            "/api/prescriptions/",
            self.valid_payload(),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        return response.data["id"]

    def create_prescription_with_image(self):

        self.client.force_authenticate(user=self.owner)

        payload = self.valid_payload()
        payload["items"] = json.dumps(payload["items"])
        payload["prescription_image"] = self.make_test_image("PNG")

        response = self.client.post(
            "/api/prescriptions/",
            payload,
            format="multipart",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        return Prescription.objects.get(
            pk=response.data["id"]
        )

    def create_revision_for_test(self):

        prescription_id = self.create_prescription_as_owner()

        self.client.force_authenticate(user=self.owner)

        response = self.client.patch(
            f"/api/prescriptions/{prescription_id}/",
            {
                "notes": "Updated notes for revision test",
                "change_reason": "Testing revision immutability",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        return PrescriptionRevision.objects.get(
            prescription_id=prescription_id
        )

    # =====================================
    # CREATE TESTS
    # =====================================

    def test_owner_can_create_prescription(self):

        self.client.force_authenticate(user=self.owner)

        response = self.client.post(
            "/api/prescriptions/",
            self.valid_payload(),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        prescription = Prescription.objects.get(
            pk=response.data["id"]
        )

        self.assertEqual(
            prescription.pharmacy_id,
            self.pharmacy1.id,
        )

        self.assertEqual(
            prescription.created_by_id,
            self.owner.id,
        )

        self.assertEqual(prescription.items.count(), 1)

    def test_manager_can_create_prescription(self):

        self.client.force_authenticate(user=self.manager)

        response = self.client.post(
            "/api/prescriptions/",
            self.valid_payload(),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

    def test_pharmacist_can_create_prescription(self):

        self.client.force_authenticate(user=self.pharmacist)

        response = self.client.post(
            "/api/prescriptions/",
            self.valid_payload(),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

    # =====================================
    # VALIDATION TESTS
    # =====================================

    def test_archived_customer_cannot_create_prescription(self):

        self.customer1.is_active = False
        self.customer1.save(update_fields=['is_active'])

        self.client.force_authenticate(user=self.owner)

        response = self.client.post(
            "/api/prescriptions/",
            self.valid_payload(),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertEqual(
            Prescription.objects.filter(
                pharmacy=self.pharmacy1
            ).count(),
            0,
        )

    def test_cross_pharmacy_customer_rejected(self):

        self.client.force_authenticate(user=self.owner)

        response = self.client.post(
            "/api/prescriptions/",
            self.valid_payload(customer=self.customer2),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_zero_quantity_rejected(self):

        self.client.force_authenticate(user=self.owner)

        payload = self.valid_payload()
        payload["items"][0]["quantity"] = 0

        response = self.client.post(
            "/api/prescriptions/",
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_empty_items_rejected(self):

        self.client.force_authenticate(user=self.owner)

        payload = self.valid_payload()
        payload["items"] = []

        response = self.client.post(
            "/api/prescriptions/",
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_future_prescription_date_rejected(self):

        self.client.force_authenticate(user=self.owner)

        payload = self.valid_payload()

        future_date = timezone.localdate() + timedelta(days=1)

        payload["prescription_date"] = future_date.isoformat()

        response = self.client.post(
            "/api/prescriptions/",
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_whitespace_doctor_name_rejected(self):

        self.client.force_authenticate(user=self.owner)

        payload = self.valid_payload()
        payload["doctor_name"] = "   "

        response = self.client.post(
            "/api/prescriptions/",
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_whitespace_medicine_name_rejected(self):

        self.client.force_authenticate(user=self.owner)

        payload = self.valid_payload()
        payload["items"][0]["medicine_name"] = "   "

        response = self.client.post(
            "/api/prescriptions/",
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_whitespace_dosage_rejected(self):

        self.client.force_authenticate(user=self.owner)

        payload = self.valid_payload()
        payload["items"][0]["dosage"] = "   "

        response = self.client.post(
            "/api/prescriptions/",
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    # =====================================
    # ROLE PERMISSION TESTS
    # =====================================

    def test_cashier_cannot_access_prescriptions(self):

        self.client.force_authenticate(user=self.cashier)

        response = self.client.get("/api/prescriptions/")

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_accountant_cannot_access_prescriptions(self):

        self.client.force_authenticate(user=self.accountant)

        response = self.client.get("/api/prescriptions/")

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_inventory_manager_cannot_access_prescriptions(self):

        self.client.force_authenticate(user=self.inventory_manager)

        response = self.client.get("/api/prescriptions/")

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_platform_admin_cannot_access_prescriptions(self):

        self.client.force_authenticate(user=self.platform_admin)

        response = self.client.get("/api/prescriptions/")

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    # =====================================
    # TENANT ISOLATION TESTS
    # =====================================

    def test_pharmacist_cannot_update_other_pharmacy_prescription(self):

        prescription = self.create_existing_prescription()

        self.client.force_authenticate(user=self.pharmacist)

        response = self.client.patch(
            f"/api/prescriptions/{prescription.id}/",
            {"notes": "Unauthorized pharmacist update"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

        prescription.refresh_from_db()

        self.assertIsNone(prescription.notes)

    def test_other_pharmacy_prescription_update_returns_404(self):

        prescription = self.create_existing_prescription()

        self.client.force_authenticate(user=self.owner)

        response = self.client.patch(
            f"/api/prescriptions/{prescription.id}/",
            {"notes": "Unauthorized update"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

        prescription.refresh_from_db()

        self.assertIsNone(prescription.notes)

    def test_other_pharmacy_prescription_returns_404(self):

        prescription = self.create_existing_prescription()

        self.client.force_authenticate(user=self.owner)

        response = self.client.get(
            f"/api/prescriptions/{prescription.id}/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    # =====================================
    # DELETE PERMISSION TEST
    # =====================================

    def test_delete_prescription_is_blocked_and_preserves_data(self):

        prescription_id = self.create_prescription_as_owner()

        self.client.force_authenticate(user=self.owner)

        update_response = self.client.patch(
            f"/api/prescriptions/{prescription_id}/",
            {
                "notes": "Updated before delete attempt",
                "change_reason": "Preparing DELETE protection test",
            },
            format="json",
        )

        self.assertEqual(
            update_response.status_code,
            status.HTTP_200_OK,
        )

        prescription = Prescription.objects.get(
            pk=prescription_id
        )

        original_item_count = prescription.items.count()

        original_revision_count = PrescriptionRevision.objects.filter(
            prescription_id=prescription_id
        ).count()

        self.assertGreater(original_revision_count, 0)

        delete_response = self.client.delete(
            f"/api/prescriptions/{prescription_id}/"
        )

        self.assertEqual(
            delete_response.status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )

        self.assertTrue(
            Prescription.objects.filter(
                pk=prescription_id
            ).exists()
        )

        self.assertEqual(
            PrescriptionItem.objects.filter(
                prescription_id=prescription_id
            ).count(),
            original_item_count,
        )

        self.assertEqual(
            PrescriptionRevision.objects.filter(
                prescription_id=prescription_id
            ).count(),
            original_revision_count,
        )

    # =====================================
    # UPDATE TESTS
    # =====================================

    def test_pharmacist_can_update_prescription(self):

        prescription_id = self.create_prescription_as_owner()

        self.client.force_authenticate(user=self.pharmacist)

        response = self.client.patch(
            f"/api/prescriptions/{prescription_id}/",
            {"notes": "Updated by pharmacist"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        prescription = Prescription.objects.get(pk=prescription_id)

        self.assertEqual(
            prescription.notes,
            "Updated by pharmacist",
        )

    def test_update_prescription_with_other_pharmacy_customer_rejected(self):

        prescription_id = self.create_prescription_as_owner()

        update_response = self.client.patch(
            f"/api/prescriptions/{prescription_id}/",
            {"customer": self.customer2.pk},
            format="json",
        )

        self.assertEqual(
            update_response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        prescription = Prescription.objects.get(pk=prescription_id)

        self.assertEqual(
            prescription.customer_id,
            self.customer1.pk,
        )

    def test_update_prescription_replaces_items(self):

        prescription_id = self.create_prescription_as_owner()

        update_payload = {
            "items": [
                {
                    "medicine_name": "Seclo 20mg",
                    "dosage": "1+0+0",
                    "duration": "7 days",
                    "quantity": 7,
                    "instructions": "Before meal",
                }
            ]
        }

        update_response = self.client.patch(
            f"/api/prescriptions/{prescription_id}/",
            update_payload,
            format="json",
        )

        self.assertEqual(
            update_response.status_code,
            status.HTTP_200_OK,
        )

        prescription = Prescription.objects.get(
            pk=prescription_id
        )

        self.assertEqual(prescription.items.count(), 1)

        self.assertEqual(
            prescription.items.first().medicine_name,
            "Seclo 20mg",
        )

    def test_update_without_items_preserves_existing_items(self):

        prescription_id = self.create_prescription_as_owner()

        update_response = self.client.patch(
            f"/api/prescriptions/{prescription_id}/",
            {"notes": "Updated prescription notes"},
            format="json",
        )

        self.assertEqual(
            update_response.status_code,
            status.HTTP_200_OK,
        )

        prescription = Prescription.objects.get(
            pk=prescription_id
        )

        self.assertEqual(prescription.items.count(), 1)

        self.assertEqual(
            prescription.items.first().medicine_name,
            "Napa 500mg",
        )

        self.assertEqual(
            prescription.notes,
            "Updated prescription notes",
        )

    # =====================================
    # AUDIT REVISION TESTS
    # =====================================

    def test_update_creates_prescription_audit_revision(self):

        prescription_id = self.create_prescription_as_owner()

        prescription = Prescription.objects.get(
            pk=prescription_id
        )

        original_notes = prescription.notes
        original_item = prescription.items.first()
        original_medicine_name = original_item.medicine_name

        self.client.force_authenticate(user=self.owner)

        response = self.client.patch(
            f"/api/prescriptions/{prescription_id}/",
            {
                "notes": "Updated prescription notes",
                "change_reason": "Correcting prescription data",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        revision = PrescriptionRevision.objects.get(
            prescription_id=prescription_id
        )

        self.assertEqual(revision.revision_number, 1)
        self.assertEqual(revision.changed_by_id, self.owner.pk)

        self.assertEqual(
            revision.change_reason,
            "Correcting prescription data",
        )

        self.assertEqual(
            revision.before_data["notes"],
            original_notes,
        )

        self.assertEqual(
            revision.before_data["items"][0]["medicine_name"],
            original_medicine_name,
        )

        self.assertEqual(
            revision.after_data["notes"],
            "Updated prescription notes",
        )

        self.assertEqual(
            revision.before_data["prescription_id"],
            prescription_id,
        )

        self.assertEqual(
            revision.after_data["prescription_id"],
            prescription_id,
        )

    def test_multiple_updates_create_sequential_revisions(self):

        prescription_id = self.create_prescription_as_owner()

        self.client.force_authenticate(user=self.owner)

        response1 = self.client.patch(
            f"/api/prescriptions/{prescription_id}/",
            {
                "notes": "First correction",
                "change_reason": "First update",
            },
            format="json",
        )

        self.assertEqual(
            response1.status_code,
            status.HTTP_200_OK,
        )

        response2 = self.client.patch(
            f"/api/prescriptions/{prescription_id}/",
            {
                "notes": "Second correction",
                "change_reason": "Second update",
            },
            format="json",
        )

        self.assertEqual(
            response2.status_code,
            status.HTTP_200_OK,
        )

        revisions = PrescriptionRevision.objects.filter(
            prescription_id=prescription_id
        ).order_by('revision_number')

        self.assertEqual(revisions.count(), 2)

        first_revision = revisions[0]
        second_revision = revisions[1]

        self.assertEqual(first_revision.revision_number, 1)
        self.assertEqual(second_revision.revision_number, 2)

        self.assertEqual(
            first_revision.after_data["notes"],
            "First correction",
        )

        self.assertEqual(
            second_revision.before_data["notes"],
            "First correction",
        )

        self.assertEqual(
            second_revision.after_data["notes"],
            "Second correction",
        )

    def test_update_rolls_back_when_item_creation_fails(self):

        prescription_id = self.create_prescription_as_owner()

        prescription = Prescription.objects.get(
            pk=prescription_id
        )

        original_notes = prescription.notes

        original_items = list(
            prescription.items.values(
                'medicine_name',
                'dosage',
                'duration',
                'quantity',
                'instructions',
            )
        )

        self.client.force_authenticate(user=self.owner)

        update_payload = {
            "notes": "This update must be rolled back",
            "items": [
                {
                    "medicine_name": "Seclo 20mg",
                    "dosage": "1+0+0",
                    "duration": "7 days",
                    "quantity": 7,
                    "instructions": "Before meal",
                }
            ],
            "change_reason": "Testing transaction rollback",
        }

        with patch(
            'prescriptions.serializers.PrescriptionItem.objects.bulk_create',
            side_effect=IntegrityError(
                "Simulated item creation failure"
            ),
        ):

            with self.assertRaises(IntegrityError):

                self.client.patch(
                    f"/api/prescriptions/{prescription_id}/",
                    update_payload,
                    format="json",
                )

        prescription.refresh_from_db()

        self.assertEqual(
            prescription.notes,
            original_notes,
        )

        restored_items = list(
            prescription.items.values(
                'medicine_name',
                'dosage',
                'duration',
                'quantity',
                'instructions',
            )
        )

        self.assertEqual(
            restored_items,
            original_items,
        )

        self.assertEqual(
            PrescriptionRevision.objects.filter(
                prescription_id=prescription_id
            ).count(),
            0,
        )

    # =====================================
    # IMAGE UPLOAD TESTS
    # =====================================

    def test_valid_prescription_image_upload(self):

        self.client.force_authenticate(user=self.owner)

        payload = self.valid_payload()
        payload["items"] = json.dumps(payload["items"])
        payload["prescription_image"] = self.make_test_image("PNG")

        with tempfile.TemporaryDirectory() as media_root:

            with self.settings(MEDIA_ROOT=media_root):

                response = self.client.post(
                    "/api/prescriptions/",
                    payload,
                    format="multipart",
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_201_CREATED,
                )

                prescription = Prescription.objects.get(
                    pk=response.data["id"]
                )

                self.assertTrue(prescription.prescription_image)

                self.assertTrue(
                    prescription.prescription_image.storage.exists(
                        prescription.prescription_image.name
                    )
                )

    def test_invalid_prescription_image_rejected(self):

        self.client.force_authenticate(user=self.owner)

        payload = self.valid_payload()
        payload["items"] = json.dumps(payload["items"])

        payload["prescription_image"] = SimpleUploadedFile(
            "fake.png",
            b"This is not a real image",
            content_type="image/png",
        )

        response = self.client.post(
            "/api/prescriptions/",
            payload,
            format="multipart",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_gif_prescription_image_rejected(self):

        self.client.force_authenticate(user=self.owner)

        payload = self.valid_payload()
        payload["items"] = json.dumps(payload["items"])
        payload["prescription_image"] = self.make_test_image("GIF")

        response = self.client.post(
            "/api/prescriptions/",
            payload,
            format="multipart",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_image_larger_than_5mb_rejected(self):

        self.client.force_authenticate(user=self.owner)

        payload = self.valid_payload()
        payload["items"] = json.dumps(payload["items"])

        payload["prescription_image"] = SimpleUploadedFile(
            "large.png",
            b"x" * (5 * 1024 * 1024 + 1),
            content_type="image/png",
        )

        response = self.client.post(
            "/api/prescriptions/",
            payload,
            format="multipart",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    # =====================================
    # ORIGINAL IMAGE PRESERVATION TESTS
    # =====================================

    def test_original_prescription_image_cannot_be_replaced(self):

        with tempfile.TemporaryDirectory() as media_root:

            with self.settings(MEDIA_ROOT=media_root):

                prescription = self.create_prescription_with_image()

                original_image_name = (
                    prescription.prescription_image.name
                )

                response = self.client.patch(
                    f"/api/prescriptions/{prescription.pk}/",
                    {
                        "prescription_image": self.make_test_image("PNG"),
                    },
                    format="multipart",
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_400_BAD_REQUEST,
                )

                prescription.refresh_from_db()

                self.assertEqual(
                    prescription.prescription_image.name,
                    original_image_name,
                )

                self.assertTrue(
                    prescription.prescription_image.storage.exists(
                        original_image_name
                    )
                )

    def test_original_prescription_image_cannot_be_removed(self):

        with tempfile.TemporaryDirectory() as media_root:

            with self.settings(MEDIA_ROOT=media_root):

                prescription = self.create_prescription_with_image()

                original_image_name = (
                    prescription.prescription_image.name
                )

                null_response = self.client.patch(
                    f"/api/prescriptions/{prescription.pk}/",
                    {
                        "prescription_image": None,
                    },
                    format="json",
                )

                self.assertEqual(
                    null_response.status_code,
                    status.HTTP_400_BAD_REQUEST,
                )

                empty_response = self.client.patch(
                    f"/api/prescriptions/{prescription.pk}/",
                    {
                        "prescription_image": "",
                    },
                    format="multipart",
                )

                self.assertEqual(
                    empty_response.status_code,
                    status.HTTP_400_BAD_REQUEST,
                )

                prescription.refresh_from_db()

                self.assertEqual(
                    prescription.prescription_image.name,
                    original_image_name,
                )

                self.assertTrue(
                    prescription.prescription_image.storage.exists(
                        original_image_name
                    )
                )

    def test_normal_update_preserves_original_image_file(self):

        with tempfile.TemporaryDirectory() as media_root:

            with self.settings(MEDIA_ROOT=media_root):

                prescription = self.create_prescription_with_image()

                original_image_name = (
                    prescription.prescription_image.name
                )

                response = self.client.patch(
                    f"/api/prescriptions/{prescription.pk}/",
                    {
                        "notes": "Updated notes without changing image",
                        "change_reason": "Testing original image preservation",
                    },
                    format="json",
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_200_OK,
                )

                prescription.refresh_from_db()

                self.assertEqual(
                    prescription.prescription_image.name,
                    original_image_name,
                )

                self.assertTrue(
                    prescription.prescription_image.storage.exists(
                        original_image_name
                    )
                )

    def test_audit_revision_preserves_original_image_reference(self):

        with tempfile.TemporaryDirectory() as media_root:

            with self.settings(MEDIA_ROOT=media_root):

                prescription = self.create_prescription_with_image()

                original_image_name = (
                    prescription.prescription_image.name
                )

                response = self.client.patch(
                    f"/api/prescriptions/{prescription.pk}/",
                    {
                        "notes": "Updated notes for image audit",
                        "change_reason": "Testing image audit preservation",
                    },
                    format="json",
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_200_OK,
                )

                revision = PrescriptionRevision.objects.get(
                    prescription=prescription,
                    revision_number=1,
                )

                self.assertEqual(
                    revision.before_data["prescription_image"],
                    original_image_name,
                )

                self.assertEqual(
                    revision.after_data["prescription_image"],
                    original_image_name,
                )

    # =====================================
    # FINAL SECURITY TESTS
    # =====================================

    def test_client_cannot_change_prescription_ownership_fields(self):

        prescription_id = self.create_prescription_as_owner()

        self.client.force_authenticate(user=self.owner)

        response = self.client.patch(
            f"/api/prescriptions/{prescription_id}/",
            {
                "pharmacy": self.pharmacy2.pk,
                "created_by": self.other_owner.pk,
                "customer": self.customer2.pk,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        prescription = Prescription.objects.get(pk=prescription_id)

        self.assertEqual(prescription.pharmacy_id, self.pharmacy1.pk)
        self.assertEqual(prescription.created_by_id, self.owner.pk)
        self.assertEqual(prescription.customer_id, self.customer1.pk)

    def test_unauthenticated_user_cannot_access_prescriptions(self):

        self.client.force_authenticate(user=None)

        response = self.client.get("/api/prescriptions/")

        self.assertIn(
            response.status_code,
            [
                status.HTTP_401_UNAUTHORIZED,
                status.HTTP_403_FORBIDDEN,
            ],
        )

    def test_pending_pharmacy_cannot_access_prescriptions(self):

        pending_pharmacy = Pharmacy.objects.create(
            name="Pending Test Pharmacy",
            owner_name="Pending Owner",
            email="pending_pharmacy_test@example.com",
            phone="01733333333",
            address="Dhaka",
            status="pending",
            is_active=True,
        )

        pending_owner = self.create_user(
            "pending_prescription_owner",
            "pharmacy_owner",
            pending_pharmacy,
        )

        self.client.force_authenticate(user=pending_owner)

        response = self.client.get("/api/prescriptions/")

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_suspended_pharmacy_cannot_access_prescriptions(self):

        suspended_pharmacy = Pharmacy.objects.create(
            name="Suspended Test Pharmacy",
            owner_name="Suspended Owner",
            email="suspended_pharmacy_test@example.com",
            phone="01744444444",
            address="Dhaka",
            status="suspended",
            is_active=True,
        )

        suspended_owner = self.create_user(
            "suspended_prescription_owner",
            "pharmacy_owner",
            suspended_pharmacy,
        )

        self.client.force_authenticate(user=suspended_owner)

        response = self.client.get("/api/prescriptions/")

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_client_cannot_override_pharmacy_or_created_by(self):

        self.client.force_authenticate(user=self.owner)

        payload = self.valid_payload()

        payload["pharmacy"] = self.pharmacy2.pk
        payload["created_by"] = self.other_owner.pk

        response = self.client.post(
            "/api/prescriptions/",
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        prescription = Prescription.objects.get(
            pk=response.data["id"]
        )

        self.assertEqual(
            prescription.pharmacy_id,
            self.pharmacy1.pk,
        )

        self.assertEqual(
            prescription.created_by_id,
            self.owner.pk,
        )

    # =====================================
    # DATABASE CONSTRAINT TEST
    # =====================================

    def test_database_rejects_non_positive_prescription_item_quantity(self):

        prescription = Prescription.objects.create(
            pharmacy=self.pharmacy1,
            customer=self.customer1,
            doctor_name="Dr. Database Test",
            prescription_date=timezone.localdate(),
            created_by=self.owner,
        )

        for invalid_quantity in [0, -1]:

            with self.subTest(quantity=invalid_quantity):

                with self.assertRaises(IntegrityError):

                    with transaction.atomic():

                        PrescriptionItem.objects.create(
                            prescription=prescription,
                            medicine_name="Database Test Medicine",
                            dosage="1+0+1",
                            quantity=invalid_quantity,
                        )

    # =====================================
    # PRESCRIPTION REVISION IMMUTABILITY
    # =====================================

    def test_new_prescription_revision_can_be_created(self):

        revision = self.create_revision_for_test()

        self.assertIsNotNone(revision.pk)

        self.assertEqual(
            revision.revision_number,
            1,
        )

        self.assertEqual(
            revision.changed_by_id,
            self.owner.pk,
        )

    def test_existing_revision_cannot_be_updated_using_save(self):

        revision = self.create_revision_for_test()

        original_data = revision.after_data.copy()

        revision.after_data = {
            "notes": "Unauthorized modification",
        }

        with self.assertRaises(ValidationError):
            revision.save()

        revision.refresh_from_db()

        self.assertEqual(
            revision.after_data,
            original_data,
        )

    def test_existing_revision_cannot_be_deleted_using_model_delete(self):

        revision = self.create_revision_for_test()

        revision_id = revision.pk

        with self.assertRaises(ValidationError):
            revision.delete()

        self.assertTrue(
            PrescriptionRevision.objects.filter(
                pk=revision_id
            ).exists()
        )

    def test_revision_queryset_update_is_blocked(self):

        revision = self.create_revision_for_test()

        with self.assertRaises(ValidationError):
            PrescriptionRevision.objects.filter(
                pk=revision.pk
            ).update(
                change_reason="Unauthorized update",
            )

        revision.refresh_from_db()

        self.assertEqual(
            revision.change_reason,
            "Testing revision immutability",
        )

    def test_revision_queryset_delete_is_blocked(self):

        revision = self.create_revision_for_test()

        revision_id = revision.pk

        with self.assertRaises(ValidationError):
            PrescriptionRevision.objects.filter(
                pk=revision_id
            ).delete()

        self.assertTrue(
            PrescriptionRevision.objects.filter(
                pk=revision_id
            ).exists()
        )

    def test_revision_queryset_bulk_update_is_blocked(self):

        revision = self.create_revision_for_test()

        revision.change_reason = "Unauthorized bulk update"

        with self.assertRaises(ValidationError):
            PrescriptionRevision.objects.bulk_update(
                [revision],
                ["change_reason"],
            )

        revision.refresh_from_db()

        self.assertEqual(
            revision.change_reason,
            "Testing revision immutability",
        )

    # =====================================
    # NEW PRESCRIPTION DELETION PROTECTION
    # =====================================

    def test_prescription_model_delete_is_blocked(self):

        prescription_id = self.create_prescription_as_owner()

        prescription = Prescription.objects.get(
            pk=prescription_id
        )

        with self.assertRaises(ValidationError):
            prescription.delete()

        self.assertTrue(
            Prescription.objects.filter(
                pk=prescription_id
            ).exists()
        )

    def test_prescription_queryset_delete_is_blocked(self):

        prescription_id = self.create_prescription_as_owner()

        with self.assertRaises(ValidationError):
            Prescription.objects.filter(
                pk=prescription_id
            ).delete()

        self.assertTrue(
            Prescription.objects.filter(
                pk=prescription_id
            ).exists()
        )

    def test_pharmacy_deletion_is_protected_by_prescription(self):

        prescription_id = self.create_prescription_as_owner()

        with self.assertRaises(ProtectedError):
            self.pharmacy1.delete()

        self.assertTrue(
            Pharmacy.objects.filter(
                pk=self.pharmacy1.pk
            ).exists()
        )

        self.assertTrue(
            Prescription.objects.filter(
                pk=prescription_id
            ).exists()
        )

    # =====================================
    # NEW PRESCRIPTION REVISION BULK CREATE
    # =====================================

    def test_revision_queryset_bulk_create_is_blocked(self):

        prescription_id = self.create_prescription_as_owner()

        prescription = Prescription.objects.get(
            pk=prescription_id
        )

        revision = PrescriptionRevision(
            prescription=prescription,
            revision_number=1,
            changed_by=self.owner,
            change_reason="Testing bulk create protection",
            before_data={"notes": "Before"},
            after_data={"notes": "After"},
        )

        with self.assertRaises(ValidationError):
            PrescriptionRevision.objects.bulk_create(
                [revision]
            )

        self.assertEqual(
            PrescriptionRevision.objects.filter(
                prescription=prescription
            ).count(),
            0,
        )
