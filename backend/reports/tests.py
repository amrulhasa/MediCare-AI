
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from rest_framework.test import APIClient
from rest_framework import status

from pharmacy.models import Pharmacy
from medicines.models import Medicine, MedicineBatch
from sales.models import Sale, SaleItem
from suppliers.models import Supplier
from purchases.models import Purchase


User = get_user_model()


class ReportsAPITestCase(TestCase):

    def setUp(self):

        self.client = APIClient()

        # ----------------------------------
        # Pharmacies
        # ----------------------------------

        self.pharmacy = Pharmacy.objects.create(
            name='Test Pharmacy',
            owner_name='Test Owner',
            email='testpharmacy@example.com',
            phone='01710000001',
            address='Dhaka, Bangladesh',
            status='approved',
            is_active=True,
        )

        self.other_pharmacy = Pharmacy.objects.create(
            name='Other Pharmacy',
            owner_name='Other Owner',
            email='otherpharmacy@example.com',
            phone='01710000002',
            address='Chittagong, Bangladesh',
            status='approved',
            is_active=True,
        )

        # ----------------------------------
        # Users
        # ----------------------------------

        self.users = {}

        roles = [
            'pharmacy_owner',
            'manager',
            'pharmacist',
            'cashier',
            'inventory_manager',
            'accountant',
        ]

        for role in roles:
            self.users[role] = User.objects.create_user(
                username=f'test_{role}',
                password='TestPassword123!',
                role=role,
                pharmacy=self.pharmacy,
            )

        self.platform_admin = User.objects.create_user(
            username='test_platform_admin',
            password='TestPassword123!',
            role='platform_admin',
            pharmacy=None,
        )

        self.other_owner = User.objects.create_user(
            username='other_owner',
            password='TestPassword123!',
            role='pharmacy_owner',
            pharmacy=self.other_pharmacy,
        )

        # ----------------------------------
        # Medicines
        # ----------------------------------

        self.today = timezone.localdate()

        self.medicine = Medicine.objects.create(
            pharmacy=self.pharmacy,
            name='Test Napa',
            generic_name='Paracetamol',
            brand_name='Beximco',
            category='Tablet',
            unit_price=Decimal('10.00'),
            reorder_level=5,
            is_active=True,
        )

        self.archived_medicine = Medicine.objects.create(
            pharmacy=self.pharmacy,
            name='Archived Medicine',
            generic_name='Archived Generic',
            brand_name='Archived Brand',
            category='Tablet',
            unit_price=Decimal('20.00'),
            reorder_level=5,
            is_active=False,
        )

        self.other_medicine = Medicine.objects.create(
            pharmacy=self.other_pharmacy,
            name='Other Pharmacy Medicine',
            generic_name='Other Generic',
            brand_name='Other Brand',
            category='Tablet',
            unit_price=Decimal('100.00'),
            reorder_level=5,
            is_active=True,
        )

        # ----------------------------------
        # Medicine Batches
        # ----------------------------------

        self.active_batch = MedicineBatch.objects.create(
            medicine=self.medicine,
            batch_number='ACTIVE-001',
            manufacturing_date=self.today - timedelta(days=30),
            expiry_date=self.today + timedelta(days=365),
            quantity=10,
            purchase_price=Decimal('4.00'),
            selling_price=Decimal('10.00'),
            is_active=True,
        )

        self.expired_batch = MedicineBatch.objects.create(
            medicine=self.medicine,
            batch_number='EXPIRED-001',
            manufacturing_date=self.today - timedelta(days=500),
            expiry_date=self.today - timedelta(days=1),
            quantity=3,
            purchase_price=Decimal('4.00'),
            selling_price=Decimal('10.00'),
            is_active=True,
        )

        self.archived_batch = MedicineBatch.objects.create(
            medicine=self.medicine,
            batch_number='ARCHIVED-001',
            manufacturing_date=self.today - timedelta(days=30),
            expiry_date=self.today + timedelta(days=365),
            quantity=100,
            purchase_price=Decimal('4.00'),
            selling_price=Decimal('10.00'),
            is_active=False,
        )

        MedicineBatch.objects.create(
            medicine=self.archived_medicine,
            batch_number='ARCHIVED-MED-001',
            manufacturing_date=self.today - timedelta(days=30),
            expiry_date=self.today + timedelta(days=365),
            quantity=200,
            purchase_price=Decimal('5.00'),
            selling_price=Decimal('20.00'),
            is_active=True,
        )

        # ----------------------------------
        # Sales
        # ----------------------------------

        self.sale = Sale.objects.create(
            pharmacy=self.pharmacy,
            invoice_number='TEST-SALE-001',
            sold_by=self.users['pharmacy_owner'],
            customer_name='Test Customer',
            total_amount=Decimal('30.00'),
            payment_method='cash',
        )

        self.sale_item = SaleItem.objects.create(
            sale=self.sale,
            medicine=self.medicine,
            batch=self.active_batch,
            quantity=3,
            unit_price=Decimal('10.00'),
            purchase_price=Decimal('4.00'),
            subtotal=Decimal('30.00'),
        )

        # Other pharmacy sale for tenant isolation tests.
        other_sale = Sale.objects.create(
            pharmacy=self.other_pharmacy,
            invoice_number='OTHER-SALE-001',
            sold_by=self.other_owner,
            total_amount=Decimal('900.00'),
            payment_method='cash',
        )

        SaleItem.objects.create(
            sale=other_sale,
            medicine=self.other_medicine,
            batch=MedicineBatch.objects.create(
                medicine=self.other_medicine,
                batch_number='OTHER-BATCH-001',
                manufacturing_date=self.today - timedelta(days=30),
                expiry_date=self.today + timedelta(days=365),
                quantity=50,
                purchase_price=Decimal('50.00'),
                selling_price=Decimal('100.00'),
                is_active=True,
            ),
            quantity=9,
            unit_price=Decimal('100.00'),
            purchase_price=Decimal('50.00'),
            subtotal=Decimal('900.00'),
        )

        # ----------------------------------
        # Suppliers
        # ----------------------------------

        self.supplier = Supplier.objects.create(
            pharmacy=self.pharmacy,
            name='Test Supplier',
            contact_person='Test Contact',
            phone='01810000001',
            email='supplier@example.com',
            address='Dhaka, Bangladesh',
        )

        # ----------------------------------
        # Purchases
        # ----------------------------------

        self.completed_purchase = Purchase.objects.create(
            pharmacy=self.pharmacy,
            supplier=self.supplier,
            invoice_number='PUR-001',
            purchased_by=self.users['pharmacy_owner'],
            total_amount=Decimal('100.00'),
            status='completed',
        )

        self.pending_purchase = Purchase.objects.create(
            pharmacy=self.pharmacy,
            supplier=self.supplier,
            invoice_number='PUR-002',
            purchased_by=self.users['pharmacy_owner'],
            total_amount=Decimal('50.00'),
            status='pending',
        )

        self.cancelled_purchase = Purchase.objects.create(
            pharmacy=self.pharmacy,
            supplier=self.supplier,
            invoice_number='PUR-003',
            purchased_by=self.users['pharmacy_owner'],
            total_amount=Decimal('25.00'),
            status='cancelled',
        )

        # Other pharmacy purchase.
        other_supplier = Supplier.objects.create(
            pharmacy=self.other_pharmacy,
            name='Other Supplier',
            phone='01810000002',
        )

        Purchase.objects.create(
            pharmacy=self.other_pharmacy,
            supplier=other_supplier,
            invoice_number='OTHER-PUR-001',
            purchased_by=self.other_owner,
            total_amount=Decimal('5000.00'),
            status='completed',
        )

        # ----------------------------------
        # Report endpoints
        # ----------------------------------

        self.report_urls = {
            'monthly_sales': '/api/reports/monthly-sales-report/',
            'daily_sales': '/api/reports/daily-sales-report/',
            'stock': '/api/reports/stock-report/',
            'purchase': '/api/reports/purchase-report/',
            'profit': '/api/reports/profit-report/',
            'top_selling': '/api/reports/top-selling-medicines/',
            'sales_trend': '/api/reports/sales-trend-report/',
        }

        self.allowed_roles = {
            'monthly_sales': [
                'pharmacy_owner',
                'manager',
                'pharmacist',
                'cashier',
                'accountant',
            ],

                'daily_sales': [
                'pharmacy_owner',
                'manager',
                'pharmacist',
                'cashier',
                'accountant',
            ],
            'sales_trend': [
                'pharmacy_owner',
                'manager',
                'pharmacist',
                'cashier',
                'accountant',
            ],
            'top_selling': [
                'pharmacy_owner',
                'manager',
                'pharmacist',
                'cashier',
                'accountant',
            ],
            'stock': [
                'pharmacy_owner',
                'manager',
                'pharmacist',
                'inventory_manager',
            ],
            'purchase': [
                'pharmacy_owner',
                'manager',
                'inventory_manager',
                'accountant',
            ],
            'profit': [
                'pharmacy_owner',
                'manager',
                'accountant',
            ],
        }

    # ==================================
    # Helper
    # ==================================

    def authenticate_as(self, user):

        self.client.force_authenticate(user=user)

    # ==================================
    # 1. Permission Tests
    # ==================================

    def test_report_role_permissions(self):

        for report_type, url in self.report_urls.items():

            allowed_roles = self.allowed_roles[report_type]

            for role, user in self.users.items():

                with self.subTest(
                    report=report_type,
                    role=role,
                ):

                    self.authenticate_as(user)

                    response = self.client.get(url)

                    if role in allowed_roles:
                        self.assertEqual(
                            response.status_code,
                            status.HTTP_200_OK,
                        )
                    else:
                        self.assertEqual(
                            response.status_code,
                            status.HTTP_403_FORBIDDEN,
                        )

    def test_platform_admin_cannot_access_reports(self):

        self.authenticate_as(self.platform_admin)

        for url in self.report_urls.values():

            with self.subTest(url=url):

                response = self.client.get(url)

                self.assertEqual(
                    response.status_code,
                    status.HTTP_403_FORBIDDEN,
                )

    def test_unauthenticated_user_cannot_access_reports(self):

        self.client.force_authenticate(user=None)

        for url in self.report_urls.values():

            with self.subTest(url=url):

                response = self.client.get(url)

                self.assertIn(
                    response.status_code,
                    [
                        status.HTTP_401_UNAUTHORIZED,
                        status.HTTP_403_FORBIDDEN,
                    ],
                )

    def test_unapproved_pharmacy_cannot_access_reports(self):

        self.pharmacy.status = 'pending'
        self.pharmacy.save(update_fields=['status'])

        self.authenticate_as(self.users['pharmacy_owner'])

        for url in self.report_urls.values():

            with self.subTest(url=url):

                response = self.client.get(url)

                self.assertEqual(
                    response.status_code,
                    status.HTTP_403_FORBIDDEN,
                )


    def test_suspended_pharmacy_cannot_access_reports(self):

        self.pharmacy.status = 'suspended'
        self.pharmacy.save(update_fields=['status'])

        self.authenticate_as(self.users['pharmacy_owner'])

        for url in self.report_urls.values():

            with self.subTest(url=url):

                response = self.client.get(url)

                self.assertEqual(
                    response.status_code,
                    status.HTTP_403_FORBIDDEN,
                )


    def test_rejected_pharmacy_cannot_access_reports(self):

        self.pharmacy.status = 'rejected'
        self.pharmacy.save(update_fields=['status'])

        self.authenticate_as(self.users['pharmacy_owner'])

        for url in self.report_urls.values():

            with self.subTest(url=url):

                response = self.client.get(url)

                self.assertEqual(
                    response.status_code,
                    status.HTTP_403_FORBIDDEN,
                )


    def test_inactive_pharmacy_cannot_access_reports(self):

        self.pharmacy.is_active = False
        self.pharmacy.save(update_fields=['is_active'])

        self.authenticate_as(self.users['pharmacy_owner'])

        for url in self.report_urls.values():

            with self.subTest(url=url):

                response = self.client.get(url)

                self.assertEqual(
                    response.status_code,
                    status.HTTP_403_FORBIDDEN,
                )


    # ==================================
    # 2. Monthly Sales Report
    # ==================================

    def test_monthly_sales_report_calculation(self):

        self.authenticate_as(self.users['pharmacy_owner'])

        response = self.client.get(
            self.report_urls['monthly_sales']
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.assertEqual(len(response.data), 1)

        result = response.data[0]

        self.assertEqual(result['total_sales'], 1)
        self.assertEqual(result['total_revenue'], Decimal('30.00'))
        self.assertEqual(result['total_items_sold'], 3)


    def test_monthly_sales_report_with_multiple_items(self):

        second_sale = Sale.objects.create(
            pharmacy=self.pharmacy,
            invoice_number='TEST-SALE-002',
            sold_by=self.users['pharmacy_owner'],
            total_amount=Decimal('20.00'),
            payment_method='cash',
        )

        SaleItem.objects.create(
            sale=second_sale,
            medicine=self.medicine,
            batch=self.active_batch,
            quantity=1,
            unit_price=Decimal('10.00'),
            purchase_price=Decimal('4.00'),
            subtotal=Decimal('10.00'),
        )

        SaleItem.objects.create(
            sale=second_sale,
            medicine=self.medicine,
            batch=self.active_batch,
            quantity=1,
            unit_price=Decimal('10.00'),
            purchase_price=Decimal('4.00'),
            subtotal=Decimal('10.00'),
        )

        self.authenticate_as(self.users['pharmacy_owner'])

        response = self.client.get(
            self.report_urls['monthly_sales']
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)

        result = response.data[0]

        self.assertEqual(result['total_sales'], 2)
        self.assertEqual(result['total_revenue'], Decimal('50.00'))
        self.assertEqual(result['total_items_sold'], 5)


    # ==================================
    # 3. Stock Report
    # ==================================

    def test_stock_report_calculation(self):

        self.authenticate_as(self.users['inventory_manager'])

        response = self.client.get(
            self.report_urls['stock']
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.assertEqual(response.data['total_medicines'], 1)
        self.assertEqual(response.data['total_stock_quantity'], 10)
        self.assertEqual(response.data['expired_stock_quantity'], 3)
        self.assertEqual(
            response.data['low_stock_medicines_count'],
            0,
        )
        self.assertEqual(
            response.data['available_stock_value'],
            Decimal('100.00'),
        )

    def test_archived_medicine_and_batch_excluded_from_stock(self):

        self.authenticate_as(self.users['inventory_manager'])

        response = self.client.get(
            self.report_urls['stock']
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # Active batch = 10.
        # Expired active batch = 3.
        # Archived batch = 100, must be excluded.
        # Archived medicine batch = 200, must be excluded.

        self.assertEqual(response.data['total_stock_quantity'], 10)
        self.assertEqual(response.data['expired_stock_quantity'], 3)
        self.assertEqual(response.data['total_medicines'], 1)

    # ==================================
    # 4. Purchase Report
    # ==================================

    def test_purchase_report_calculation(self):

        self.authenticate_as(self.users['accountant'])

        response = self.client.get(
            self.report_urls['purchase']
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        data = response.data

        self.assertEqual(data['total_purchases'], 3)
        self.assertEqual(
            data['total_purchase_amount'],
            Decimal('175.00'),
        )

        self.assertEqual(data['completed_purchases'], 1)
        self.assertEqual(
            data['completed_purchase_amount'],
            Decimal('100.00'),
        )

        self.assertEqual(data['pending_purchases'], 1)
        self.assertEqual(
            data['pending_purchase_amount'],
            Decimal('50.00'),
        )

        self.assertEqual(data['cancelled_purchases'], 1)
        self.assertEqual(
            data['cancelled_purchase_amount'],
            Decimal('25.00'),
        )


        # Supplier-wise summary
        self.assertEqual(len(data['supplier_summary']), 1)

        supplier_data = data['supplier_summary'][0]

        self.assertEqual(
            supplier_data['supplier__name'],
            'Test Supplier',
        )
        self.assertEqual(
            supplier_data['total_purchases'],
            3,
        )
        self.assertEqual(
            supplier_data['total_purchase_amount'],
            Decimal('175.00'),
        )

        # Purchase transaction details
        self.assertEqual(len(data['details']), 3)

        purchase_details = {
            item['invoice_number']: item
            for item in data['details']
        }

        self.assertEqual(
            set(purchase_details.keys()),
            {'PUR-001', 'PUR-002', 'PUR-003'},
        )

        completed = purchase_details['PUR-001']

        self.assertEqual(
            completed['supplier__name'],
            'Test Supplier',
        )
        self.assertEqual(
            completed['purchased_by__username'],
            self.users['pharmacy_owner'].username,
        )
        self.assertEqual(
            completed['status'],
            'completed',
        )
        self.assertEqual(
            completed['total_amount'],
            Decimal('100.00'),
        )

        self.assertEqual(
            purchase_details['PUR-002']['status'],
            'pending',
        )
        self.assertEqual(
            purchase_details['PUR-003']['status'],
            'cancelled',
        )


    # ==================================
    # 5. Profit Report
    # ==================================

    def test_profit_report_uses_historical_purchase_price(self):

        self.authenticate_as(self.users['accountant'])

        # Change current batch price after the sale.
        self.active_batch.purchase_price = Decimal('8.00')
        self.active_batch.save(update_fields=['purchase_price'])

        response = self.client.get(
            self.report_urls['profit']
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # Historical sale purchase price = 4.00
        # Quantity = 3
        # Revenue = 30.00
        # Cost = 12.00
        # Profit = 18.00

        self.assertEqual(
            response.data['total_revenue'],
            Decimal('30.00'),
        )

        self.assertEqual(
            response.data['total_cost'],
            Decimal('12.00'),
        )

        self.assertEqual(
            response.data['gross_profit'],
            Decimal('18.00'),
        )

    # ==================================
    # 6. Top Selling Medicines
    # ==================================

    def test_top_selling_medicines_report(self):

        self.authenticate_as(self.users['pharmacist'])

        response = self.client.get(
            self.report_urls['top_selling']
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.assertEqual(len(response.data), 1)

        result = response.data[0]

        self.assertEqual(
            result['medicine__name'],
            'Test Napa',
        )

        self.assertEqual(result['total_quantity_sold'], 3)

        self.assertEqual(
            result['total_revenue'],
            Decimal('30.00'),
        )

        self.assertEqual(result['total_sales'], 1)

    # ==================================
    # 7. Sales Trend
    # ==================================

    def test_sales_trend_report_calculation(self):

        self.authenticate_as(self.users['manager'])

        response = self.client.get(
            self.report_urls['sales_trend']
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.assertEqual(len(response.data), 1)

        result = response.data[0]

        self.assertEqual(result['total_sales'], 1)

        self.assertEqual(
            result['total_revenue'],
            Decimal('30.00'),
        )

            # ==================================
    # 8. Daily Sales Report
    # ==================================

    def test_daily_sales_report_calculation_and_details(self):

        self.authenticate_as(self.users['pharmacy_owner'])

        response = self.client.get(
            self.report_urls['daily_sales']
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        self.assertEqual(
            response.data['date'],
            self.today.isoformat()
        )

        summary = response.data['summary']

        self.assertEqual(summary['total_sales'], 1)
        self.assertEqual(
            summary['total_revenue'],
            Decimal('30.00')
        )
        self.assertEqual(summary['total_items_sold'], 3)
        self.assertEqual(
            summary['average_sale_value'],
            Decimal('30.00')
        )

        self.assertEqual(len(response.data['details']), 1)

        detail = response.data['details'][0]

        self.assertEqual(
            detail['invoice_number'],
            'TEST-SALE-001'
        )
        self.assertEqual(
            detail['cashier_username'],
            self.users['pharmacy_owner'].username
        )
        self.assertEqual(detail['payment_method'], 'cash')
        self.assertEqual(
            detail['amount'],
            Decimal('30.00')
        )

    def test_daily_sales_report_date_filter(self):

        self.authenticate_as(self.users['manager'])

        future_date = (
            self.today + timedelta(days=1)
        ).isoformat()

        response = self.client.get(
            self.report_urls['daily_sales'],
            {'date': future_date}
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        self.assertEqual(
            response.data['date'],
            future_date
        )

        self.assertEqual(
            response.data['summary']['total_sales'],
            0
        )

        self.assertEqual(
            response.data['summary']['total_revenue'],
            Decimal('0.00')
        )

        self.assertEqual(
            response.data['summary']['total_items_sold'],
            0
        )

        self.assertEqual(response.data['details'], [])

    def test_daily_sales_report_invalid_date(self):

        self.authenticate_as(self.users['pharmacy_owner'])

        response = self.client.get(
            self.report_urls['daily_sales'],
            {'date': '17-12-2026'}
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

    def test_daily_sales_report_tenant_isolation(self):

        self.authenticate_as(self.other_owner)

        response = self.client.get(
            self.report_urls['daily_sales']
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        summary = response.data['summary']

        self.assertEqual(summary['total_sales'], 1)

        self.assertEqual(
            summary['total_revenue'],
            Decimal('900.00')
        )

        self.assertEqual(
            summary['total_items_sold'],
            9
        )

        self.assertEqual(
    response.data['details'][0]['invoice_number'],
    'OTHER-SALE-001'
)

    # ==================================
    # 8. Tenant Isolation
    # ==================================

    def test_monthly_sales_tenant_isolation(self):

        self.authenticate_as(self.users['pharmacy_owner'])

        response = self.client.get(
            self.report_urls['monthly_sales']
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        total_revenue = sum(
            item['total_revenue']
            for item in response.data
        )

        self.assertEqual(total_revenue, Decimal('30.00'))

    def test_stock_report_tenant_isolation(self):

        self.authenticate_as(self.users['inventory_manager'])

        response = self.client.get(
            self.report_urls['stock']
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.assertEqual(response.data['total_medicines'], 1)
        self.assertEqual(response.data['total_stock_quantity'], 10)

    def test_purchase_report_tenant_isolation(self):

        self.authenticate_as(self.users['accountant'])

        response = self.client.get(
            self.report_urls['purchase']
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.assertEqual(
            response.data['total_purchase_amount'],
            Decimal('175.00'),
        )


        # Supplier summary must contain only current pharmacy data.
        self.assertEqual(
            len(response.data['supplier_summary']),
            1,
        )

        self.assertEqual(
            response.data['supplier_summary'][0]['supplier__name'],
            'Test Supplier',
        )

        # Transaction details must exclude other pharmacy purchases.
        self.assertEqual(
            len(response.data['details']),
            3,
        )

        invoice_numbers = {
            item['invoice_number']
            for item in response.data['details']
        }

        self.assertEqual(
            invoice_numbers,
            {'PUR-001', 'PUR-002', 'PUR-003'},
        )

        self.assertNotIn(
            'OTHER-PUR-001',
            invoice_numbers,
        )


    def test_profit_report_tenant_isolation(self):

        self.authenticate_as(self.users['accountant'])

        response = self.client.get(
            self.report_urls['profit']
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.assertEqual(
            response.data['total_revenue'],
            Decimal('30.00'),
        )

        self.assertEqual(
            response.data['total_cost'],
            Decimal('12.00'),
        )


    def test_all_reports_return_only_authenticated_pharmacy_data(self):

        self.authenticate_as(self.other_owner)

        # 1. Monthly Sales Report
        response = self.client.get(
            self.report_urls['monthly_sales']
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]['total_sales'], 1)
        self.assertEqual(
            response.data[0]['total_revenue'],
            Decimal('900.00'),
        )
        self.assertEqual(response.data[0]['total_items_sold'], 9)

        # 2. Stock Report
        response = self.client.get(
            self.report_urls['stock']
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['total_medicines'], 1)
        self.assertEqual(response.data['total_stock_quantity'], 50)
        self.assertEqual(
            response.data['available_stock_value'],
            Decimal('5000.00'),
        )

        # 3. Purchase Report
        response = self.client.get(
            self.report_urls['purchase']
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['total_purchases'], 1)
        self.assertEqual(
            response.data['total_purchase_amount'],
            Decimal('5000.00'),
        )

        # 4. Profit Report
        response = self.client.get(
            self.report_urls['profit']
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.data['total_revenue'],
            Decimal('900.00'),
        )
        self.assertEqual(
            response.data['total_cost'],
            Decimal('450.00'),
        )
        self.assertEqual(
            response.data['gross_profit'],
            Decimal('450.00'),
        )

        # 5. Top Selling Medicines
        response = self.client.get(
            self.report_urls['top_selling']
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(
            response.data[0]['medicine__name'],
            'Other Pharmacy Medicine',
        )
        self.assertEqual(
            response.data[0]['total_quantity_sold'],
            9,
        )

        # 6. Sales Trend Report
        response = self.client.get(
            self.report_urls['sales_trend']
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]['total_sales'], 1)
        self.assertEqual(
            response.data[0]['total_revenue'],
            Decimal('900.00'),
        )

