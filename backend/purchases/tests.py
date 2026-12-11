
from datetime import timedelta
from decimal import Decimal
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest.mock import patch

from django.test import TransactionTestCase, skipUnlessDBFeature
from django.urls import reverse
from django.utils import timezone
from django.db import close_old_connections

from rest_framework.test import APITestCase, APIClient
from rest_framework import status

from accounts.models import User
from pharmacy.models import Pharmacy
from suppliers.models import Supplier
from medicines.models import Medicine, MedicineBatch
from notifications.models import Notification
from .models import Purchase, PurchaseItem


class PurchaseAPITests(APITestCase):

    def setUp(self):

        self.pharmacy = Pharmacy.objects.create(
            name='Test Pharmacy',
            owner_name='Test Owner',
            email='testpharmacy@example.com',
            phone='01711111111',
            address='Dhaka',
            status='approved',
            is_verified=True,
            is_active=True,
        )

        self.other_pharmacy = Pharmacy.objects.create(
            name='Other Pharmacy',
            owner_name='Other Owner',
            email='otherpharmacy@example.com',
            phone='01811111111',
            address='Dhaka',
            status='approved',
            is_verified=True,
            is_active=True,
        )

        self.owner = User.objects.create_user(
            username='purchase_owner',
            email='owner@example.com',
            password='TestPassword123!',
            role='pharmacy_owner',
            pharmacy=self.pharmacy,
        )

        self.manager = User.objects.create_user(
            username='purchase_manager',
            email='manager@example.com',
            password='TestPassword123!',
            role='manager',
            pharmacy=self.pharmacy,
        )

        self.inventory_manager = User.objects.create_user(
            username='purchase_inventory',
            email='inventory@example.com',
            password='TestPassword123!',
            role='inventory_manager',
            pharmacy=self.pharmacy,
        )

        self.pharmacist = User.objects.create_user(
            username='purchase_pharmacist',
            email='pharmacist@example.com',
            password='TestPassword123!',
            role='pharmacist',
            pharmacy=self.pharmacy,
        )

        self.cashier = User.objects.create_user(
            username='purchase_cashier',
            email='cashier@example.com',
            password='TestPassword123!',
            role='cashier',
            pharmacy=self.pharmacy,
        )

        self.accountant = User.objects.create_user(
            username='purchase_accountant',
            email='accountant@example.com',
            password='TestPassword123!',
            role='accountant',
            pharmacy=self.pharmacy,
        )

        self.platform_admin = User.objects.create_user(
            username='purchase_platform_admin',
            email='platform@example.com',
            password='TestPassword123!',
            role='platform_admin',
            pharmacy=None,
        )

        self.supplier = Supplier.objects.create(
            pharmacy=self.pharmacy,
            name='Test Supplier',
            phone='01911111111',
        )

        self.other_supplier = Supplier.objects.create(
            pharmacy=self.other_pharmacy,
            name='Other Supplier',
            phone='01922222222',
        )

        self.medicine = Medicine.objects.create(
            pharmacy=self.pharmacy,
            name='Napa',
            generic_name='Paracetamol',
            brand_name='Beximco',
            category='Tablet',
            unit_price=Decimal('2.00'),
            reorder_level=10,
            is_active=True,
        )

        self.other_medicine = Medicine.objects.create(
            pharmacy=self.other_pharmacy,
            name='Other Medicine',
            generic_name='Other Generic',
            brand_name='Other Brand',
            category='Tablet',
            unit_price=Decimal('5.00'),
            reorder_level=10,
            is_active=True,
        )

        self.today = timezone.localdate()
        self.manufacturing_date = self.today - timedelta(days=30)
        self.expiry_date = self.today + timedelta(days=365)

        self.client.force_authenticate(user=self.owner)

    # --------------------------------------------------
    # URL HELPERS
    # --------------------------------------------------

    def purchase_list_url(self):
        return reverse('purchase-list')

    def purchase_detail_url(self, purchase_id):
        return reverse(
            'purchase-detail',
            kwargs={'pk': purchase_id}
        )

    def complete_url(self, purchase_id):
        return reverse(
            'purchase-complete',
            kwargs={'pk': purchase_id}
        )

    def cancel_url(self, purchase_id):
        return reverse(
            'purchase-cancel',
            kwargs={'pk': purchase_id}
        )

    # --------------------------------------------------
    # PAYLOAD HELPERS
    # --------------------------------------------------

    def purchase_item_payload(
        self,
        medicine=None,
        batch_number='BATCH-001',
        quantity=10,
        purchase_price='1.00',
        selling_price='2.00',
    ):

        return {
            'medicine': medicine.id if medicine else self.medicine.id,
            'batch_number': batch_number,
            'manufacturing_date': self.manufacturing_date.isoformat(),
            'expiry_date': self.expiry_date.isoformat(),
            'quantity': quantity,
            'purchase_price': purchase_price,
            'selling_price': selling_price,
        }

    def create_purchase(self, items=None, invoice_number='INV-001'):

        # Preserve an explicitly supplied empty list.
        if items is None:
            items = [
                self.purchase_item_payload()
            ]

        payload = {
            'supplier': self.supplier.id,
            'invoice_number': invoice_number,
            'items': items,
        }

        return self.client.post(
            self.purchase_list_url(),
            payload,
            format='json'
        )

    def create_purchase_directly(
        self,
        medicine=None,
        batch_number='BATCH-001'
    ):

        purchase = Purchase.objects.create(
            pharmacy=self.pharmacy,
            supplier=self.supplier,
            invoice_number=f'DIRECT-{Purchase.objects.count() + 1}',
            purchased_by=self.owner,
        )

        PurchaseItem.objects.create(
            purchase=purchase,
            medicine=medicine or self.medicine,
            batch_number=batch_number,
            manufacturing_date=self.manufacturing_date,
            expiry_date=self.expiry_date,
            quantity=10,
            purchase_price=Decimal('1.00'),
            selling_price=Decimal('2.00'),
            subtotal=Decimal('10.00'),
        )

        return purchase

    # --------------------------------------------------
    # PURCHASE CREATION TESTS
    # --------------------------------------------------

    def test_owner_can_create_purchase(self):

        response = self.create_purchase()

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED
        )

        purchase = Purchase.objects.get(
            invoice_number='INV-001',
            pharmacy=self.pharmacy,
        )

        self.assertEqual(purchase.status, 'pending')
        self.assertEqual(purchase.purchased_by, self.owner)
        self.assertEqual(purchase.total_amount, Decimal('10.00'))

    def test_purchase_creation_does_not_update_stock(self):

        response = self.create_purchase()

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED
        )

        self.assertFalse(
            MedicineBatch.objects.filter(
                medicine=self.medicine,
                batch_number='BATCH-001',
            ).exists()
        )

    def test_empty_purchase_items_rejected(self):

        response = self.create_purchase(items=[])

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

    def test_duplicate_invoice_rejected(self):

        first = self.create_purchase(
            invoice_number='DUPLICATE-001'
        )

        second = self.create_purchase(
            invoice_number='DUPLICATE-001'
        )

        self.assertEqual(
            first.status_code,
            status.HTTP_201_CREATED
        )

        self.assertEqual(
            second.status_code,
            status.HTTP_400_BAD_REQUEST
        )

        self.assertEqual(
            Purchase.objects.filter(
                pharmacy=self.pharmacy,
                invoice_number='DUPLICATE-001',
            ).count(),
            1
        )

    def test_foreign_pharmacy_supplier_rejected(self):

        payload = {
            'supplier': self.other_supplier.id,
            'invoice_number': 'FOREIGN-SUPPLIER-001',
            'items': [
                self.purchase_item_payload()
            ],
        }

        response = self.client.post(
            self.purchase_list_url(),
            payload,
            format='json'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

    def test_foreign_pharmacy_medicine_rejected(self):

        response = self.create_purchase(
            items=[
                self.purchase_item_payload(
                    medicine=self.other_medicine
                )
            ]
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

    def test_archived_medicine_purchase_rejected(self):

        self.medicine.is_active = False
        self.medicine.save(update_fields=['is_active'])

        response = self.create_purchase()

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

    def test_zero_quantity_rejected(self):

        response = self.create_purchase(
            items=[
                self.purchase_item_payload(quantity=0)
            ]
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

    def test_invalid_batch_dates_rejected(self):

        payload = self.purchase_item_payload()

        payload['expiry_date'] = (
            self.manufacturing_date - timedelta(days=1)
        ).isoformat()

        response = self.create_purchase(items=[payload])

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

    def test_selling_price_lower_than_purchase_price_rejected(self):

        response = self.create_purchase(
            items=[
                self.purchase_item_payload(
                    purchase_price='10.00',
                    selling_price='5.00',
                )
            ]
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

    def test_negative_purchase_price_rejected(self):

        response = self.create_purchase(
            items=[
                self.purchase_item_payload(
                    purchase_price='-1.00'
                )
            ]
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

    # --------------------------------------------------
    # PURCHASE COMPLETION TESTS
    # --------------------------------------------------

    def test_complete_purchase_creates_new_batch(self):

        response = self.create_purchase()
        purchase_id = response.data['id']

        complete_response = self.client.post(
            self.complete_url(purchase_id)
        )

        self.assertEqual(
            complete_response.status_code,
            status.HTTP_200_OK
        )

        batch = MedicineBatch.objects.get(
            medicine=self.medicine,
            batch_number='BATCH-001',
        )

        self.assertEqual(batch.quantity, 10)
        self.assertTrue(batch.is_active)

        purchase = Purchase.objects.get(id=purchase_id)
        self.assertEqual(purchase.status, 'completed')

    def test_completed_purchase_notifies_only_allowed_roles(self):

        response = self.create_purchase()
        purchase_id = response.data['id']

        with self.captureOnCommitCallbacks(execute=True):
            complete_response = self.client.post(
                self.complete_url(purchase_id)
            )

        self.assertEqual(
            complete_response.status_code,
            status.HTTP_200_OK
        )

        notifications = Notification.objects.filter(
            pharmacy=self.pharmacy,
            notification_type='purchase',
            title=f'Purchase Completed: #{purchase_id}',
        )

        notified_user_ids = set(
            notifications.values_list('recipient_id', flat=True)
        )

        expected_user_ids = {
            self.owner.id,
            self.manager.id,
            self.inventory_manager.id,
        }

        self.assertEqual(
            notified_user_ids,
            expected_user_ids
        )

        self.assertEqual(notifications.count(), 3)

        for notification in notifications:
            self.assertIn(
                'Invoice: INV-001',
                notification.message
            )

            self.assertIn(
                'Supplier: Test Supplier',
                notification.message
            )

    @patch(
        'purchases.views.create_purchase_notification',
        side_effect=RuntimeError(
            'Notification service unavailable'
        )
    )
    def test_purchase_completion_succeeds_if_notification_fails(
        self,
        mock_notification
    ):

        response = self.create_purchase()
        purchase_id = response.data['id']

        with self.captureOnCommitCallbacks(execute=True):
            complete_response = self.client.post(
                self.complete_url(purchase_id)
            )

        self.assertEqual(
            complete_response.status_code,
            status.HTTP_200_OK
        )

        purchase = Purchase.objects.get(id=purchase_id)

        self.assertEqual(
            purchase.status,
            'completed'
        )

        self.assertTrue(
            MedicineBatch.objects.filter(
                medicine=self.medicine,
                batch_number='BATCH-001',
                quantity=10,
            ).exists()
        )

        mock_notification.assert_called_once()

    def test_complete_purchase_updates_existing_batch(self):

        batch = MedicineBatch.objects.create(
            medicine=self.medicine,
            batch_number='BATCH-001',
            manufacturing_date=self.manufacturing_date,
            expiry_date=self.expiry_date,
            quantity=50,
            purchase_price=Decimal('1.00'),
            selling_price=Decimal('2.00'),
        )

        response = self.create_purchase()
        purchase_id = response.data['id']

        complete_response = self.client.post(
            self.complete_url(purchase_id)
        )

        self.assertEqual(
            complete_response.status_code,
            status.HTTP_200_OK
        )

        batch.refresh_from_db()
        self.assertEqual(batch.quantity, 60)

    def test_complete_purchase_with_duplicate_batch_items(self):

        items = [
            self.purchase_item_payload(
                batch_number='DUP-BATCH',
                quantity=10,
            ),
            self.purchase_item_payload(
                batch_number='DUP-BATCH',
                quantity=15,
            ),
        ]

        response = self.create_purchase(items=items)

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED
        )

        complete_response = self.client.post(
            self.complete_url(response.data['id'])
        )

        self.assertEqual(
            complete_response.status_code,
            status.HTTP_200_OK
        )

        batch = MedicineBatch.objects.get(
            medicine=self.medicine,
            batch_number='DUP-BATCH',
        )

        self.assertEqual(batch.quantity, 25)

    def test_second_completion_rejected(self):

        response = self.create_purchase()
        purchase_id = response.data['id']

        first = self.client.post(
            self.complete_url(purchase_id)
        )

        second = self.client.post(
            self.complete_url(purchase_id)
        )

        self.assertEqual(
            first.status_code,
            status.HTTP_200_OK
        )

        self.assertEqual(
            second.status_code,
            status.HTTP_400_BAD_REQUEST
        )

        batch = MedicineBatch.objects.get(
            medicine=self.medicine,
            batch_number='BATCH-001',
        )

        self.assertEqual(batch.quantity, 10)

    def test_expired_batch_purchase_completion_rejected(self):

        purchase = self.create_purchase_directly()

        PurchaseItem.objects.filter(
            purchase=purchase
        ).update(
            expiry_date=self.today - timedelta(days=1)
        )

        response = self.client.post(
            self.complete_url(purchase.id)
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

        purchase.refresh_from_db()

        self.assertEqual(
            purchase.status,
            'pending'
        )

        self.assertFalse(
            MedicineBatch.objects.filter(
                medicine=self.medicine,
                batch_number='BATCH-001',
            ).exists()
        )

    def test_archived_existing_batch_completion_rejected(self):

        MedicineBatch.objects.create(
            medicine=self.medicine,
            batch_number='BATCH-001',
            manufacturing_date=self.manufacturing_date,
            expiry_date=self.expiry_date,
            quantity=50,
            purchase_price=Decimal('1.00'),
            selling_price=Decimal('2.00'),
            is_active=False,
        )

        purchase = self.create_purchase_directly()

        response = self.client.post(
            self.complete_url(purchase.id)
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

        purchase.refresh_from_db()
        self.assertEqual(purchase.status, 'pending')

        batch = MedicineBatch.objects.get(
            medicine=self.medicine,
            batch_number='BATCH-001',
        )

        self.assertEqual(batch.quantity, 50)

    def test_batch_details_mismatch_rejected(self):

        MedicineBatch.objects.create(
            medicine=self.medicine,
            batch_number='BATCH-001',
            manufacturing_date=self.manufacturing_date,
            expiry_date=self.expiry_date,
            quantity=50,
            purchase_price=Decimal('1.50'),
            selling_price=Decimal('2.00'),
        )

        purchase = self.create_purchase_directly()

        response = self.client.post(
            self.complete_url(purchase.id)
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

        batch = MedicineBatch.objects.get(
            medicine=self.medicine,
            batch_number='BATCH-001',
        )

        self.assertEqual(batch.quantity, 50)

        purchase.refresh_from_db()
        self.assertEqual(purchase.status, 'pending')

    def test_completion_failure_does_not_partially_update_stock(self):

        existing_batch = MedicineBatch.objects.create(
            medicine=self.medicine,
            batch_number='EXISTING-BATCH',
            manufacturing_date=self.manufacturing_date,
            expiry_date=self.expiry_date,
            quantity=50,
            purchase_price=Decimal('1.00'),
            selling_price=Decimal('2.00'),
        )

        MedicineBatch.objects.create(
            medicine=self.medicine,
            batch_number='ARCHIVED-BATCH',
            manufacturing_date=self.manufacturing_date,
            expiry_date=self.expiry_date,
            quantity=20,
            purchase_price=Decimal('1.00'),
            selling_price=Decimal('2.00'),
            is_active=False,
        )

        purchase = Purchase.objects.create(
            pharmacy=self.pharmacy,
            supplier=self.supplier,
            invoice_number='ROLLBACK-001',
            purchased_by=self.owner,
        )

        PurchaseItem.objects.create(
            purchase=purchase,
            medicine=self.medicine,
            batch_number='EXISTING-BATCH',
            manufacturing_date=self.manufacturing_date,
            expiry_date=self.expiry_date,
            quantity=10,
            purchase_price=Decimal('1.00'),
            selling_price=Decimal('2.00'),
            subtotal=Decimal('10.00'),
        )

        PurchaseItem.objects.create(
            purchase=purchase,
            medicine=self.medicine,
            batch_number='ARCHIVED-BATCH',
            manufacturing_date=self.manufacturing_date,
            expiry_date=self.expiry_date,
            quantity=5,
            purchase_price=Decimal('1.00'),
            selling_price=Decimal('2.00'),
            subtotal=Decimal('5.00'),
        )

        response = self.client.post(
            self.complete_url(purchase.id)
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

        existing_batch.refresh_from_db()
        purchase.refresh_from_db()

        self.assertEqual(existing_batch.quantity, 50)
        self.assertEqual(purchase.status, 'pending')

    # --------------------------------------------------
    # PURCHASE CANCELLATION TESTS
    # --------------------------------------------------

    def test_cancel_purchase(self):

        response = self.create_purchase()
        purchase_id = response.data['id']

        cancel_response = self.client.post(
            self.cancel_url(purchase_id)
        )

        self.assertEqual(
            cancel_response.status_code,
            status.HTTP_200_OK
        )

        purchase = Purchase.objects.get(id=purchase_id)
        self.assertEqual(purchase.status, 'cancelled')

        self.assertFalse(
            MedicineBatch.objects.filter(
                medicine=self.medicine
            ).exists()
        )

    def test_cancelled_purchase_notifies_only_allowed_roles(self):

        response = self.create_purchase()
        purchase_id = response.data['id']

        with self.captureOnCommitCallbacks(execute=True):
            cancel_response = self.client.post(
                self.cancel_url(purchase_id)
            )

        self.assertEqual(
            cancel_response.status_code,
            status.HTTP_200_OK
        )

        notifications = Notification.objects.filter(
            pharmacy=self.pharmacy,
            notification_type='purchase',
            title=f'Purchase Cancelled: #{purchase_id}',
        )

        notified_user_ids = set(
            notifications.values_list('recipient_id', flat=True)
        )

        expected_user_ids = {
            self.owner.id,
            self.manager.id,
            self.inventory_manager.id,
        }

        self.assertEqual(
            notified_user_ids,
            expected_user_ids
        )

        self.assertEqual(notifications.count(), 3)

    @patch(
        'purchases.views.create_purchase_notification',
        side_effect=RuntimeError(
            'Notification service unavailable'
        )
    )
    def test_purchase_cancellation_succeeds_if_notification_fails(
        self,
        mock_notification
    ):

        response = self.create_purchase()
        purchase_id = response.data['id']

        with self.captureOnCommitCallbacks(execute=True):
            cancel_response = self.client.post(
                self.cancel_url(purchase_id)
            )

        self.assertEqual(
            cancel_response.status_code,
            status.HTTP_200_OK
        )

        purchase = Purchase.objects.get(id=purchase_id)

        self.assertEqual(
            purchase.status,
            'cancelled'
        )

        self.assertFalse(
            MedicineBatch.objects.filter(
                medicine=self.medicine
            ).exists()
        )

        mock_notification.assert_called_once()

    def test_second_cancellation_rejected(self):

        response = self.create_purchase()
        purchase_id = response.data['id']

        first = self.client.post(
            self.cancel_url(purchase_id)
        )

        second = self.client.post(
            self.cancel_url(purchase_id)
        )

        self.assertEqual(
            first.status_code,
            status.HTTP_200_OK
        )

        self.assertEqual(
            second.status_code,
            status.HTTP_400_BAD_REQUEST
        )

    def test_completed_purchase_cannot_be_cancelled(self):

        response = self.create_purchase()
        purchase_id = response.data['id']

        self.client.post(
            self.complete_url(purchase_id)
        )

        cancel_response = self.client.post(
            self.cancel_url(purchase_id)
        )

        self.assertEqual(
            cancel_response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

    # --------------------------------------------------
    # TENANT ISOLATION TESTS
    # --------------------------------------------------

    def test_other_pharmacy_cannot_view_purchase(self):

        purchase = self.create_purchase_directly()

        other_user = User.objects.create_user(
            username='other_owner',
            email='otherowner@example.com',
            password='TestPassword123!',
            role='pharmacy_owner',
            pharmacy=self.other_pharmacy,
        )

        self.client.force_authenticate(user=other_user)

        response = self.client.get(
            self.purchase_detail_url(purchase.id)
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND
        )

    def test_purchase_list_only_shows_own_pharmacy(self):

        self.create_purchase_directly()

        other_owner = User.objects.create_user(
            username='other_owner2',
            email='otherowner2@example.com',
            password='TestPassword123!',
            role='pharmacy_owner',
            pharmacy=self.other_pharmacy,
        )

        other_purchase = Purchase.objects.create(
            pharmacy=self.other_pharmacy,
            supplier=self.other_supplier,
            invoice_number='OTHER-001',
            purchased_by=other_owner,
        )

        response = self.client.get(
            self.purchase_list_url()
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        returned_ids = [
            item['id'] for item in response.data
        ]

        self.assertNotIn(
            other_purchase.id,
            returned_ids
        )

    def test_other_pharmacy_cannot_complete_purchase(self):

        other_owner = User.objects.create_user(
            username='other_owner3',
            email='otherowner3@example.com',
            password='TestPassword123!',
            role='pharmacy_owner',
            pharmacy=self.other_pharmacy,
        )

        other_purchase = Purchase.objects.create(
            pharmacy=self.other_pharmacy,
            supplier=self.other_supplier,
            invoice_number='OTHER-002',
            purchased_by=other_owner,
        )

        self.client.force_authenticate(user=self.owner)

        response = self.client.post(
            self.complete_url(other_purchase.id)
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND
        )

    # --------------------------------------------------
    # ROLE PERMISSION TESTS
    # --------------------------------------------------

    def test_manager_can_view_purchases(self):

        self.client.force_authenticate(user=self.manager)

        response = self.client.get(
            self.purchase_list_url()
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

    def test_inventory_manager_can_create_purchase(self):

        self.client.force_authenticate(
            user=self.inventory_manager
        )

        response = self.create_purchase(
            invoice_number='INVENTORY-001'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED
        )

    def test_pharmacist_cannot_view_purchases(self):

        self.client.force_authenticate(user=self.pharmacist)

        response = self.client.get(
            self.purchase_list_url()
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN
        )

    def test_cashier_cannot_view_purchases(self):

        self.client.force_authenticate(user=self.cashier)

        response = self.client.get(
            self.purchase_list_url()
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN
        )

    def test_accountant_cannot_view_purchases(self):

        self.client.force_authenticate(user=self.accountant)

        response = self.client.get(
            self.purchase_list_url()
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN
        )

    def test_platform_admin_cannot_view_purchases(self):

        self.client.force_authenticate(
            user=self.platform_admin
        )

        response = self.client.get(
            self.purchase_list_url()
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN
        )


    def test_pending_purchase_allows_basic_field_update(self):

        purchase = self.create_purchase_directly()

        response = self.client.patch(
            self.purchase_detail_url(purchase.id),
            {'invoice_number': 'INV-UPDATED'},
            format='json'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        purchase.refresh_from_db()

        self.assertEqual(
            purchase.invoice_number,
            'INV-UPDATED'
        )

    def test_pending_purchase_items_cannot_be_updated(self):

        purchase = self.create_purchase_directly()

        response = self.client.patch(
            self.purchase_detail_url(purchase.id),
            {
                'items': [
                    self.purchase_item_payload(
                        batch_number='CHANGED-BATCH',
                        quantity=50,
                    )
                ]
            },
            format='json'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

        purchase.refresh_from_db()

        self.assertFalse(
            PurchaseItem.objects.filter(
                purchase=purchase,
                batch_number='CHANGED-BATCH',
            ).exists()
        )

    def test_completed_purchase_cannot_be_updated(self):

        purchase = self.create_purchase_directly()

        purchase.status = 'completed'
        purchase.save(update_fields=['status'])

        response = self.client.patch(
            self.purchase_detail_url(purchase.id),
            {'invoice_number': 'INV-CHANGED'},
            format='json'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

        purchase.refresh_from_db()

        self.assertNotEqual(
            purchase.invoice_number,
            'INV-CHANGED'
        )


    def test_delete_purchase_is_blocked(self):

        purchase = self.create_purchase_directly()

        response = self.client.delete(
            self.purchase_detail_url(purchase.id)
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN
        )

        self.assertTrue(
            Purchase.objects.filter(id=purchase.id).exists()
        )


# ======================================================
# POSTGRESQL CONCURRENCY TEST
# ======================================================

class PurchaseConcurrencyTests(TransactionTestCase):

    reset_sequences = True

    def setUp(self):

        self.pharmacy = Pharmacy.objects.create(
            name='Concurrency Pharmacy',
            owner_name='Concurrency Owner',
            email='concurrency@example.com',
            phone='01611111111',
            address='Dhaka',
            status='approved',
            is_verified=True,
            is_active=True,
        )

        self.owner = User.objects.create_user(
            username='concurrency_owner',
            email='concurrencyowner@example.com',
            password='TestPassword123!',
            role='pharmacy_owner',
            pharmacy=self.pharmacy,
        )

        self.supplier = Supplier.objects.create(
            pharmacy=self.pharmacy,
            name='Concurrency Supplier',
            phone='01622222222',
        )

        self.medicine = Medicine.objects.create(
            pharmacy=self.pharmacy,
            name='Concurrency Medicine',
            generic_name='Test Generic',
            brand_name='Test Brand',
            category='Tablet',
            unit_price=Decimal('2.00'),
            reorder_level=10,
            is_active=True,
        )

        today = timezone.localdate()

        self.purchase = Purchase.objects.create(
            pharmacy=self.pharmacy,
            supplier=self.supplier,
            invoice_number='CONCURRENT-001',
            purchased_by=self.owner,
        )

        PurchaseItem.objects.create(
            purchase=self.purchase,
            medicine=self.medicine,
            batch_number='CONCURRENT-BATCH',
            manufacturing_date=today - timedelta(days=30),
            expiry_date=today + timedelta(days=365),
            quantity=20,
            purchase_price=Decimal('1.00'),
            selling_price=Decimal('2.00'),
            subtotal=Decimal('20.00'),
        )

    @skipUnlessDBFeature('has_select_for_update')
    def test_concurrent_completion_updates_stock_only_once(self):

        barrier = Barrier(2)

        url = reverse(
            'purchase-complete',
            kwargs={'pk': self.purchase.id}
        )

        def complete_purchase():

            close_old_connections()

            try:
                client = APIClient()
                client.force_authenticate(user=self.owner)

                barrier.wait(timeout=15)

                response = client.post(url)

                return response.status_code

            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=2) as executor:

            futures = [
                executor.submit(complete_purchase),
                executor.submit(complete_purchase),
            ]

            results = [
                future.result(timeout=60)
                for future in futures
            ]

        self.assertEqual(
            results.count(status.HTTP_200_OK),
            1
        )

        self.assertEqual(
            results.count(status.HTTP_400_BAD_REQUEST),
            1
        )

        batch = MedicineBatch.objects.get(
            medicine=self.medicine,
            batch_number='CONCURRENT-BATCH',
        )

        self.assertEqual(batch.quantity, 20)

        self.purchase.refresh_from_db()

        self.assertEqual(
            self.purchase.status,
            'completed'
        )
