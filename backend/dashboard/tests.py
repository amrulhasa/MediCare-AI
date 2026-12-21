
from datetime import date, timedelta
from decimal import Decimal

from django.test import TestCase
from django.utils import timezone

from rest_framework.test import APIClient

from accounts.models import User
from pharmacy.models import Pharmacy
from medicines.models import Medicine, MedicineBatch
from customers.models import Customer
from suppliers.models import Supplier
from sales.models import Sale


class DashboardAPITests(TestCase):

    def setUp(self):
        self.client = APIClient()

        self.pharmacy = Pharmacy.objects.create(
            name='Dashboard Test Pharmacy',
            email='dashboard@test.com',
            status='approved',
            is_active=True,
        )

        self.owner = User.objects.create_user(
            username='dashboard_owner',
            email='dashboard_owner@test.com',
            password='TestPassword123!',
            role='pharmacy_owner',
            pharmacy=self.pharmacy,
        )

        self.url = '/api/dashboard/'

    def test_platform_admin_cannot_access_dashboard(self):
        platform_admin = User.objects.create_user(
            username='dashboard_platform_admin',
            email='platform_admin_dashboard@test.com',
            password='TestPassword123!',
            role='platform_admin',
            pharmacy=None,
        )

        self.authenticate(platform_admin)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 403)

    def test_pending_pharmacy_cannot_access_dashboard(self):
        self.pharmacy.status = 'pending'
        self.pharmacy.save(update_fields=['status'])

        self.authenticate(self.owner)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 403)

    def test_rejected_pharmacy_cannot_access_dashboard(self):
        self.pharmacy.status = 'rejected'
        self.pharmacy.save(update_fields=['status'])

        self.authenticate(self.owner)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 403)

    def test_suspended_pharmacy_cannot_access_dashboard(self):
        self.pharmacy.status = 'suspended'
        self.pharmacy.save(update_fields=['status'])

        self.authenticate(self.owner)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 403)

    def test_inactive_pharmacy_cannot_access_dashboard(self):
        self.pharmacy.is_active = False
        self.pharmacy.save(update_fields=['is_active'])

        self.authenticate(self.owner)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 403)

    # ==========================================
    # Helper Methods
    # ==========================================

    def authenticate(self, user):
        self.client.force_authenticate(user=user)

    def create_medicine(
        self,
        name='Test Medicine',
        price='10.00',
        reorder_level=10,
        is_active=True,
        pharmacy=None,
    ):
        return Medicine.objects.create(
            pharmacy=pharmacy or self.pharmacy,
            name=name,
            generic_name=name,
            brand_name='Test Brand',
            category='Tablet',
            unit_price=Decimal(price),
            reorder_level=reorder_level,
            is_active=is_active,
        )

    def create_batch(
        self,
        medicine,
        batch_number,
        quantity,
        expiry_date,
        is_active=True,
    ):
        return MedicineBatch.objects.create(
            medicine=medicine,
            batch_number=batch_number,
            manufacturing_date=date.today() - timedelta(days=30),
            expiry_date=expiry_date,
            quantity=quantity,
            purchase_price=Decimal('5.00'),
            selling_price=Decimal('10.00'),
            is_active=is_active,
        )

    def create_sale(self, invoice, amount, created_at=None):
        sale = Sale.objects.create(
            pharmacy=self.pharmacy,
            invoice_number=invoice,
            sold_by=self.owner,
            customer_name='Test Customer',
            customer_phone='01700000000',
            total_amount=Decimal(amount),
            payment_method='cash',
        )

        if created_at:
            Sale.objects.filter(pk=sale.pk).update(
                created_at=created_at
            )
            sale.refresh_from_db()

        return sale

    # ==========================================
    # Authentication Tests
    # ==========================================

    def test_unauthenticated_user_cannot_access_dashboard(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 401)

    def test_owner_can_access_dashboard(self):
        self.authenticate(self.owner)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertIn('summary', response.data)
        self.assertIn('inventory_alerts', response.data)
        self.assertIn('recent_sales', response.data)

    # ==========================================
    # Dashboard Summary Tests
    # ==========================================

    def test_dashboard_summary_counts_pharmacy_records(self):
        self.authenticate(self.owner)

        self.create_medicine()

        Customer.objects.create(
            pharmacy=self.pharmacy,
            name='Dashboard Customer',
            phone='01711111111',
        )

        Supplier.objects.create(
            pharmacy=self.pharmacy,
            name='Dashboard Supplier',
            phone='01811111111',
        )

        self.create_sale('DASH-001', '100.00')

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        summary = response.data['summary']

        self.assertEqual(summary['total_medicines'], 1)
        self.assertEqual(summary['total_customers'], 1)
        self.assertEqual(summary['total_suppliers'], 1)
        self.assertEqual(summary['total_sales'], 1)
        self.assertEqual(
            summary['total_revenue'],
            Decimal('100.00'),
        )

    def test_dashboard_excludes_other_pharmacy_data(self):
        self.authenticate(self.owner)

        other_pharmacy = Pharmacy.objects.create(
            name='Other Dashboard Pharmacy',
            email='other_dashboard@test.com',
            status='approved',
            is_active=True,
        )

        self.create_medicine(
            name='Other Medicine',
            price='20.00',
            reorder_level=5,
            pharmacy=other_pharmacy,
        )

        Sale.objects.create(
            pharmacy=other_pharmacy,
            invoice_number='OTHER-001',
            sold_by=self.owner,
            customer_name='Other Customer',
            customer_phone='01722222222',
            total_amount=Decimal('500.00'),
            payment_method='cash',
        )

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        summary = response.data['summary']

        self.assertEqual(summary['total_medicines'], 0)
        self.assertEqual(summary['total_sales'], 0)
        self.assertEqual(summary['total_revenue'], 0)

    # ==========================================
    # Archived Medicine Tests
    # ==========================================

    def test_archived_medicine_should_not_count_in_dashboard(self):
        self.authenticate(self.owner)

        self.create_medicine(
            name='Archived Medicine',
            is_active=False,
        )

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.data['summary']['total_medicines'],
            0,
        )

    def test_archived_medicine_stock_should_not_be_counted(self):
        self.authenticate(self.owner)

        medicine = self.create_medicine(
            name='Archived Medicine',
            is_active=False,
        )

        self.create_batch(
            medicine,
            'ARCHIVED-MEDICINE-BATCH',
            100,
            date.today() + timedelta(days=100),
        )

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.data['summary']['total_stock_value'],
            0,
        )

    # ==========================================
    # Stock Calculation Tests
    # ==========================================

    def test_archived_batch_should_not_count_in_stock(self):
        self.authenticate(self.owner)

        medicine = self.create_medicine()

        self.create_batch(
            medicine,
            'ARCHIVED-BATCH',
            100,
            date.today() + timedelta(days=100),
            is_active=False,
        )

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.data['summary']['total_stock_value'],
            0,
        )

    def test_expired_batch_should_not_count_in_available_stock(self):
        self.authenticate(self.owner)

        medicine = self.create_medicine()

        self.create_batch(
            medicine,
            'EXPIRED-BATCH',
            100,
            date.today() - timedelta(days=1),
        )

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.data['summary']['total_stock_value'],
            0,
        )

    def test_low_stock_count_is_calculated(self):
        self.authenticate(self.owner)

        medicine = self.create_medicine(
            reorder_level=10,
        )

        self.create_batch(
            medicine,
            'LOW-STOCK-BATCH',
            5,
            date.today() + timedelta(days=100),
        )

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.data['inventory_alerts']['low_stock_count'],
            1,
        )

    # ==========================================
    # Customer Tests
    # ==========================================

    def test_archived_customer_should_not_be_counted(self):
        self.authenticate(self.owner)

        Customer.objects.create(
            pharmacy=self.pharmacy,
            name='Archived Customer',
            phone='01733333333',
            is_active=False,
        )

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.data['summary']['total_customers'],
            0,
        )

    # ==========================================
    # Expiry Alert Tests
    # ==========================================

    def test_expiry_alerts_are_calculated(self):
        self.authenticate(self.owner)

        medicine = self.create_medicine()

        self.create_batch(
            medicine,
            'EXPIRED-ALERT',
            10,
            date.today() - timedelta(days=1),
        )

        self.create_batch(
            medicine,
            'EXPIRING-ALERT',
            10,
            date.today() + timedelta(days=10),
        )

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        alerts = response.data['inventory_alerts']

        self.assertEqual(
            alerts['expired_batches_count'],
            1,
        )

        self.assertEqual(
            alerts['expiring_soon_batches_count'],
            1,
        )

    def test_archived_batch_should_not_appear_in_expiry_alerts(self):
        self.authenticate(self.owner)

        medicine = self.create_medicine()

        self.create_batch(
            medicine,
            'ARCHIVED-EXPIRED',
            10,
            date.today() - timedelta(days=1),
            is_active=False,
        )

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        alerts = response.data['inventory_alerts']

        self.assertEqual(
            alerts['expired_batches_count'],
            0,
        )

        self.assertEqual(
            alerts['expiring_soon_batches_count'],
            0,
        )

    def test_zero_quantity_batch_should_not_appear_in_expiry_alerts(self):
        self.authenticate(self.owner)

        medicine = self.create_medicine()

        self.create_batch(
            medicine,
            'EMPTY-EXPIRED',
            0,
            date.today() - timedelta(days=1),
        )

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.data['inventory_alerts']['expired_batches_count'],
            0,
        )

    # ==========================================
    # Sales Tests
    # ==========================================

    def test_today_sales_and_revenue_are_calculated(self):
        self.authenticate(self.owner)

        self.create_sale('TODAY-001', '100.00')

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        summary = response.data['summary']

        self.assertEqual(summary['today_sales'], 1)

        self.assertEqual(
            summary['today_revenue'],
            Decimal('100.00'),
        )

    def test_recent_sales_returns_latest_five(self):
        self.authenticate(self.owner)

        for number in range(7):
            self.create_sale(
                f'RECENT-{number}',
                '10.00',
                timezone.now() - timedelta(minutes=number),
            )

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            len(response.data['recent_sales']),
            5,
        )


    # ==========================================
    # Role-Based Dashboard Access Tests
    # ==========================================

    def create_role_user(self, role):
        return User.objects.create_user(
            username=f'dashboard_{role}',
            email=f'dashboard_{role}@test.com',
            password='TestPassword123!',
            role=role,
            pharmacy=self.pharmacy,
        )

    def test_cashier_dashboard_access(self):
        cashier = self.create_role_user('cashier')
        self.authenticate(cashier)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        summary = response.data['summary']

        self.assertIn('total_medicines', summary)
        self.assertIn('total_stock', summary)
        self.assertIn('total_sales', summary)
        self.assertIn('total_revenue', summary)
        self.assertIn('total_customers', summary)

        self.assertNotIn('total_suppliers', summary)
        self.assertEqual(response.data['inventory_alerts'], {})

    def test_inventory_manager_dashboard_access(self):
        inventory_manager = self.create_role_user('inventory_manager')
        self.authenticate(inventory_manager)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        summary = response.data['summary']

        self.assertIn('total_medicines', summary)
        self.assertIn('total_stock', summary)
        self.assertIn('total_suppliers', summary)

        self.assertNotIn('total_sales', summary)
        self.assertNotIn('total_revenue', summary)
        self.assertNotIn('total_customers', summary)

        self.assertIn(
            'low_stock_count',
            response.data['inventory_alerts'],
        )

        self.assertEqual(response.data['recent_sales'], [])
        self.assertEqual(response.data['sales_performance'], [])

    def test_accountant_dashboard_access(self):
        accountant = self.create_role_user('accountant')
        self.authenticate(accountant)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        summary = response.data['summary']

        self.assertIn('total_sales', summary)
        self.assertIn('total_revenue', summary)
        self.assertIn('today_sales', summary)
        self.assertIn('today_revenue', summary)

        self.assertNotIn('total_customers', summary)
        self.assertNotIn('total_suppliers', summary)

        self.assertEqual(response.data['inventory_alerts'], {})

    def test_pharmacist_dashboard_access(self):
        pharmacist = self.create_role_user('pharmacist')
        self.authenticate(pharmacist)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        summary = response.data['summary']

        self.assertIn('total_customers', summary)
        self.assertIn('total_sales', summary)
        self.assertIn('total_revenue', summary)

        self.assertNotIn('total_suppliers', summary)

        self.assertIn(
            'low_stock_count',
            response.data['inventory_alerts'],
        )

    def test_manager_dashboard_access(self):
        manager = self.create_role_user('manager')
        self.authenticate(manager)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        summary = response.data['summary']

        self.assertIn('total_customers', summary)
        self.assertIn('total_suppliers', summary)
        self.assertIn('total_sales', summary)
        self.assertIn('total_revenue', summary)

        self.assertIn(
            'low_stock_count',
            response.data['inventory_alerts'],
        )