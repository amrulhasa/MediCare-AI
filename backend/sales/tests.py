from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from decimal import Decimal
from threading import Barrier

from django.db import close_old_connections
from django.test import TestCase, TransactionTestCase
from django.urls import reverse

from rest_framework.test import APIClient

from accounts.models import User
from pharmacy.models import Pharmacy
from medicines.models import Medicine, MedicineBatch
from suppliers.models import Supplier
from purchases.models import Purchase

from .models import Sale, SaleItem

class SalesIntegrationTests(TestCase):
        # 21. Client cannot manipulate sale price
    def test_client_cannot_manipulate_unit_price(self):

        payload = self.get_payload(
            invoice="PRICE-TAMPER-001"
        )

        payload["items"][0]["unit_price"] = "1.00"

        response = self.client.post(
            self.sale_url,
            payload,
            format="json",
        )

        self.assertEqual(response.status_code, 201)

        sale = Sale.objects.get(
            invoice_number="PRICE-TAMPER-001"
        )

        sale_item = sale.items.get()

        self.assertEqual(
            sale_item.unit_price,
            Decimal("15.00"),
        )

        self.assertEqual(
            sale_item.subtotal,
            Decimal("30.00"),
        )

    # 22. Client cannot manipulate subtotal
    def test_client_cannot_manipulate_subtotal(self):

        payload = self.get_payload(
            invoice="SUBTOTAL-TAMPER-001"
        )

        payload["items"][0]["subtotal"] = "1.00"

        response = self.client.post(
            self.sale_url,
            payload,
            format="json",
        )

        self.assertEqual(response.status_code, 201)

        sale = Sale.objects.get(
            invoice_number="SUBTOTAL-TAMPER-001"
        )

        sale_item = sale.items.get()

        self.assertEqual(
            sale_item.subtotal,
            Decimal("30.00"),
        )

        self.assertEqual(
            sale.total_amount,
            Decimal("30.00"),
        )

    # 23. Medicine and batch from different pharmacies are rejected
    def test_medicine_and_batch_from_different_pharmacies_rejected(self):

        other_medicine = Medicine.objects.create(
            pharmacy=self.other_pharmacy,
            name="Other Pharmacy Medicine",
            generic_name="Test Generic",
            brand_name="Other Brand",
            category="Tablet",
            unit_price=Decimal("10.00"),
            reorder_level=10,
        )

        other_batch = MedicineBatch.objects.create(
            medicine=other_medicine,
            batch_number="OTHER-PHARMACY-BATCH",
            manufacturing_date=date.today() - timedelta(days=30),
            expiry_date=date.today() + timedelta(days=365),
            quantity=50,
            purchase_price=Decimal("5.00"),
            selling_price=Decimal("10.00"),
        )

        payload = self.get_payload(
            medicine=self.medicine,
            batch=other_batch,
            invoice="CROSS-PHARMACY-BATCH-001",
        )

        response = self.client.post(
            self.sale_url,
            payload,
            format="json",
        )

        self.assertEqual(response.status_code, 400)

        self.assertEqual(Sale.objects.count(), 0)

        other_batch.refresh_from_db()
        self.assertEqual(other_batch.quantity, 50)

    def setUp(self):

        self.client = APIClient()

        self.pharmacy = Pharmacy.objects.create(
            name="Sales Test Pharmacy",
            owner_name="Test Owner",
            email="sales1@test.com",
            phone="01711111111",
            address="Dhaka",
            status="approved",
            is_verified=True,
            is_active=True,
        )

        self.other_pharmacy = Pharmacy.objects.create(
            name="Other Test Pharmacy",
            owner_name="Other Owner",
            email="sales2@test.com",
            phone="01722222222",
            address="Dhaka",
            status="approved",
            is_verified=True,
            is_active=True,
        )

        self.owner = User.objects.create_user(
            username="sales_test_owner",
            password="TestPassword123!",
            role="pharmacy_owner",
            pharmacy=self.pharmacy,
        )

        self.other_owner = User.objects.create_user(
            username="other_sales_owner",
            password="TestPassword123!",
            role="pharmacy_owner",
            pharmacy=self.other_pharmacy,
        )

        self.client.force_authenticate(user=self.owner)

        self.medicine = Medicine.objects.create(
            pharmacy=self.pharmacy,
            name="Test Napa",
            generic_name="Paracetamol",
            brand_name="Beximco",
            category="Tablet",
            unit_price=Decimal("12.00"),
            reorder_level=10,
        )

        self.batch = MedicineBatch.objects.create(
            medicine=self.medicine,
            batch_number="TEST-BATCH-001",
            manufacturing_date=date.today() - timedelta(days=30),
            expiry_date=date.today() + timedelta(days=365),
            quantity=100,
            purchase_price=Decimal("10.00"),
            selling_price=Decimal("15.00"),
        )

        self.sale_url = reverse("sale-list")

    def get_payload(
        self,
        medicine=None,
        batch=None,
        quantity=2,
        invoice="INV-TEST-001",
    ):

        return {
            "invoice_number": invoice,
            "customer_name": "Test Customer",
            "customer_phone": "01712345678",
            "payment_method": "cash",
            "items": [
                {
                    "medicine": (
                        medicine.id if medicine else self.medicine.id
                    ),
                    "batch": (
                        batch.id if batch else self.batch.id
                    ),
                    "quantity": quantity,
                }
            ],
        }

    # 1. Successful sale
    def test_owner_can_create_sale_with_active_medicine_and_batch(self):

        response = self.client.post(
            self.sale_url,
            self.get_payload(),
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(Sale.objects.count(), 1)
        self.assertEqual(SaleItem.objects.count(), 1)

        self.batch.refresh_from_db()
        self.assertEqual(self.batch.quantity, 98)

        sale = Sale.objects.get(invoice_number="INV-TEST-001")

        self.assertEqual(sale.total_amount, Decimal("30.00"))
        self.assertEqual(sale.pharmacy, self.pharmacy)

    # 2. Archived medicine cannot be sold
    def test_archived_medicine_sale_is_rejected(self):

        self.medicine.is_active = False
        self.medicine.save()

        response = self.client.post(
            self.sale_url,
            self.get_payload(),
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(Sale.objects.count(), 0)

        self.batch.refresh_from_db()
        self.assertEqual(self.batch.quantity, 100)

    # 3. Archived batch cannot be sold
    def test_archived_batch_sale_is_rejected(self):

        self.batch.is_active = False
        self.batch.save()

        response = self.client.post(
            self.sale_url,
            self.get_payload(),
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(Sale.objects.count(), 0)

        self.batch.refresh_from_db()
        self.assertEqual(self.batch.quantity, 100)

    # 4. Other pharmacy medicine cannot be sold
    def test_other_pharmacy_medicine_sale_is_rejected(self):

        other_medicine = Medicine.objects.create(
            pharmacy=self.other_pharmacy,
            name="Other Napa",
            generic_name="Paracetamol",
            brand_name="Other Brand",
            category="Tablet",
            unit_price=Decimal("12.00"),
            reorder_level=10,
        )

        other_batch = MedicineBatch.objects.create(
            medicine=other_medicine,
            batch_number="OTHER-BATCH-001",
            manufacturing_date=date.today() - timedelta(days=30),
            expiry_date=date.today() + timedelta(days=365),
            quantity=50,
            purchase_price=Decimal("10.00"),
            selling_price=Decimal("15.00"),
        )

        response = self.client.post(
            self.sale_url,
            self.get_payload(
                medicine=other_medicine,
                batch=other_batch,
            ),
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(Sale.objects.count(), 0)

        other_batch.refresh_from_db()
        self.assertEqual(other_batch.quantity, 50)

    # 5. Expired batch cannot be sold
    def test_expired_batch_sale_is_rejected(self):

        self.batch.expiry_date = date.today() - timedelta(days=1)
        self.batch.save()

        response = self.client.post(
            self.sale_url,
            self.get_payload(),
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(Sale.objects.count(), 0)

        self.batch.refresh_from_db()
        self.assertEqual(self.batch.quantity, 100)

    # 6. Insufficient stock cannot be sold
    def test_insufficient_stock_sale_is_rejected(self):

        response = self.client.post(
            self.sale_url,
            self.get_payload(quantity=101),
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(Sale.objects.count(), 0)

        self.batch.refresh_from_db()
        self.assertEqual(self.batch.quantity, 100)

    # 7. Failed multi-item sale rolls back previous stock deduction
    def test_failed_sale_rolls_back_all_stock_changes(self):

        second_medicine = Medicine.objects.create(
            pharmacy=self.pharmacy,
            name="Test Seclo",
            generic_name="Omeprazole",
            brand_name="Square",
            category="Capsule",
            unit_price=Decimal("20.00"),
            reorder_level=10,
        )

        second_batch = MedicineBatch.objects.create(
            medicine=second_medicine,
            batch_number="TEST-BATCH-002",
            manufacturing_date=date.today() - timedelta(days=30),
            expiry_date=date.today() + timedelta(days=365),
            quantity=5,
            purchase_price=Decimal("15.00"),
            selling_price=Decimal("20.00"),
        )

        payload = {
            "invoice_number": "INV-ROLLBACK-001",
            "customer_name": "Rollback Customer",
            "payment_method": "cash",
            "items": [
                {
                    "medicine": self.medicine.id,
                    "batch": self.batch.id,
                    "quantity": 2,
                },
                {
                    "medicine": second_medicine.id,
                    "batch": second_batch.id,
                    "quantity": 10,
                },
            ],
        }

        response = self.client.post(
            self.sale_url,
            payload,
            format="json",
        )

        self.assertEqual(response.status_code, 400)

        self.batch.refresh_from_db()
        second_batch.refresh_from_db()

        self.assertEqual(self.batch.quantity, 100)
        self.assertEqual(second_batch.quantity, 5)

        self.assertEqual(Sale.objects.count(), 0)
        self.assertEqual(SaleItem.objects.count(), 0)

    # 8. Zero quantity sale is rejected
    def test_zero_quantity_sale_is_rejected(self):

        response = self.client.post(
            self.sale_url,
            self.get_payload(quantity=0),
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(Sale.objects.count(), 0)

        self.batch.refresh_from_db()
        self.assertEqual(self.batch.quantity, 100)

    # 9. Accountant can view sales and reports
    def test_accountant_can_view_sales_and_reports(self):

        accountant = User.objects.create_user(
            username="sales_accountant",
            password="TestPassword123!",
            role="accountant",
            pharmacy=self.pharmacy,
        )

        self.client.force_authenticate(user=accountant)

        endpoints = [
            reverse("sale-list"),
            reverse("sales-summary"),
            reverse("daily-sales-report"),
            (
                reverse("sales-report")
                + "?start_date=2026-12-01&end_date=2026-12-04"
            ),
            reverse("payment-method-report"),
        ]

        for endpoint in endpoints:

            response = self.client.get(endpoint)

            self.assertEqual(
                response.status_code,
                200,
                f"Accountant failed to access {endpoint}",
            )

    # 10. Accountant cannot create a sale
    def test_accountant_cannot_create_sale(self):

        accountant = User.objects.create_user(
            username="accountant_no_sale",
            password="TestPassword123!",
            role="accountant",
            pharmacy=self.pharmacy,
        )

        self.client.force_authenticate(user=accountant)

        response = self.client.post(
            self.sale_url,
            self.get_payload(),
            format="json",
        )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(Sale.objects.count(), 0)

        self.batch.refresh_from_db()
        self.assertEqual(self.batch.quantity, 100)

    # 11. Inventory manager cannot access sales
    def test_inventory_manager_cannot_access_sales(self):

        inventory_manager = User.objects.create_user(
            username="sales_inventory_manager",
            password="TestPassword123!",
            role="inventory_manager",
            pharmacy=self.pharmacy,
        )

        self.client.force_authenticate(user=inventory_manager)

        endpoints = [
            reverse("sale-list"),
            reverse("sales-summary"),
            reverse("daily-sales-report"),
            reverse("sales-report"),
            reverse("payment-method-report"),
        ]

        for endpoint in endpoints:

            response = self.client.get(endpoint)

            self.assertEqual(
                response.status_code,
                403,
                f"Inventory manager accessed {endpoint}",
            )

    # 12. Platform admin cannot access sales or reports
    def test_platform_admin_cannot_access_sales_reports(self):

        platform_admin = User.objects.create_user(
            username="sales_platform_admin",
            password="TestPassword123!",
            role="platform_admin",
        )

        self.client.force_authenticate(user=platform_admin)

        endpoints = [
            reverse("sale-list"),
            reverse("sales-summary"),
            reverse("daily-sales-report"),
            reverse("sales-report"),
            reverse("payment-method-report"),
        ]

        for endpoint in endpoints:

            response = self.client.get(endpoint)

            self.assertEqual(
                response.status_code,
                403,
                f"Platform admin accessed {endpoint}",
            )

    # 13. Missing date parameters are rejected
    def test_sales_report_requires_both_dates(self):

        response = self.client.get(
            reverse("sales-report")
        )

        self.assertEqual(response.status_code, 400)

    # 14. Invalid date format is rejected
    def test_sales_report_rejects_invalid_date_format(self):

        response = self.client.get(
            reverse("sales-report"),
            {
                "start_date": "invalid-date",
                "end_date": "2026-12-04",
            },
        )

        self.assertEqual(response.status_code, 400)

    # 15. Start date cannot be later than end date
    def test_sales_report_rejects_reversed_date_range(self):

        response = self.client.get(
            reverse("sales-report"),
            {
                "start_date": "2026-12-05",
                "end_date": "2026-12-04",
            },
        )

        self.assertEqual(response.status_code, 400)

    # 16. Reports must contain only the current pharmacy's data
    def test_reports_are_isolated_by_pharmacy(self):

        own_sale = Sale.objects.create(
            pharmacy=self.pharmacy,
            invoice_number="OWN-REPORT-001",
            sold_by=self.owner,
            total_amount=Decimal("30.00"),
            payment_method="cash",
        )

        SaleItem.objects.create(
            sale=own_sale,
            medicine=self.medicine,
            batch=self.batch,
            quantity=2,
            unit_price=Decimal("15.00"),
            subtotal=Decimal("30.00"),
        )

        other_medicine = Medicine.objects.create(
            pharmacy=self.other_pharmacy,
            name="Other Report Medicine",
            generic_name="Other Generic",
            brand_name="Other Brand",
            category="Tablet",
            unit_price=Decimal("20.00"),
            reorder_level=10,
        )

        MedicineBatch.objects.create(
            medicine=other_medicine,
            batch_number="OTHER-REPORT-001",
            manufacturing_date=date.today() - timedelta(days=30),
            expiry_date=date.today() + timedelta(days=365),
            quantity=50,
            purchase_price=Decimal("15.00"),
            selling_price=Decimal("20.00"),
        )

        Sale.objects.create(
            pharmacy=self.other_pharmacy,
            invoice_number="OTHER-REPORT-001",
            sold_by=self.other_owner,
            total_amount=Decimal("200.00"),
            payment_method="card",
        )

        # Summary report
        summary_response = self.client.get(
            reverse("sales-summary")
        )

        self.assertEqual(summary_response.status_code, 200)
        self.assertEqual(summary_response.data["total_sales"], 1)

        self.assertEqual(
            Decimal(str(summary_response.data["total_revenue"])),
            Decimal("30.00"),
        )

        self.assertEqual(
            summary_response.data["total_items_sold"],
            2,
        )

        # Daily report
        daily_response = self.client.get(
            reverse("daily-sales-report")
        )

        self.assertEqual(daily_response.status_code, 200)
        self.assertEqual(
            daily_response.data["summary"]["total_sales"],
            1,
        )

        self.assertEqual(
            Decimal(str(daily_response.data["summary"]["total_revenue"])),
            Decimal("30.00"),
        )

        self.assertEqual(
            daily_response.data["summary"]["total_items_sold"],
            2,
        )

        # Date-range report
        today = date.today().isoformat()

        range_response = self.client.get(
            reverse("sales-report"),
            {
                "start_date": today,
                "end_date": today,
            },
        )

        self.assertEqual(range_response.status_code, 200)
        self.assertEqual(range_response.data["total_sales"], 1)

        self.assertEqual(
            Decimal(str(range_response.data["total_revenue"])),
            Decimal("30.00"),
        )

        # Payment method report
        payment_response = self.client.get(
            reverse("payment-method-report")
        )

        self.assertEqual(payment_response.status_code, 200)
        self.assertEqual(len(payment_response.data), 1)

        self.assertEqual(
            payment_response.data[0]["payment_method"],
            "cash",
        )

        self.assertEqual(
            Decimal(str(payment_response.data[0]["total_revenue"])),
            Decimal("30.00"),
        )

    # 17. Duplicate invoice number is rejected
    def test_duplicate_invoice_number_is_rejected(self):

        Sale.objects.create(
            pharmacy=self.pharmacy,
            invoice_number="DUPLICATE-001",
            sold_by=self.owner,
            total_amount=Decimal("10.00"),
            payment_method="cash",
        )

        payload = self.get_payload(
            invoice="DUPLICATE-001"
        )

        response = self.client.post(
            self.sale_url,
            payload,
            format="json",
        )

        self.assertEqual(response.status_code, 400)

        self.assertEqual(
            Sale.objects.filter(
                pharmacy=self.pharmacy,
                invoice_number="DUPLICATE-001",
            ).count(),
            1,
        )

    # 18. Same batch in multiple items deducts stock correctly
    def test_same_batch_multiple_items_deduct_stock_correctly(self):

        initial_stock = self.batch.quantity

        payload = self.get_payload(
            invoice="REPEATED-BATCH-001",
            quantity=2,
        )

        payload["items"].append({
            "medicine": self.medicine.id,
            "batch": self.batch.id,
            "quantity": 3,
        })

        response = self.client.post(
            self.sale_url,
            payload,
            format="json",
        )

        self.assertEqual(response.status_code, 201)

        self.batch.refresh_from_db()

        self.assertEqual(
            self.batch.quantity,
            initial_stock - 5,
        )

        sale = Sale.objects.get(
            invoice_number="REPEATED-BATCH-001"
        )

        self.assertEqual(sale.items.count(), 2)
        self.assertEqual(sale.total_amount, Decimal("75.00"))

    # 19. Sale update and delete methods are blocked
    def test_sale_update_and_delete_methods_are_blocked(self):

        sale = Sale.objects.create(
            pharmacy=self.pharmacy,
            invoice_number="IMMUTABLE-001",
            sold_by=self.owner,
            total_amount=Decimal("10.00"),
            payment_method="cash",
        )

        detail_url = reverse(
            "sale-detail",
            kwargs={"pk": sale.id},
        )

        put_response = self.client.put(
            detail_url,
            {},
            format="json",
        )

        patch_response = self.client.patch(
            detail_url,
            {"customer_name": "Changed"},
            format="json",
        )

        delete_response = self.client.delete(
            detail_url
        )

        # SalePermission returns 403 for these methods.
        self.assertEqual(put_response.status_code, 403)
        self.assertEqual(patch_response.status_code, 403)
        self.assertEqual(delete_response.status_code, 403)

        sale.refresh_from_db()

        self.assertIsNone(sale.customer_name)
        self.assertEqual(
            sale.total_amount,
            Decimal("10.00"),
        )

        self.assertEqual(Sale.objects.count(), 1)
            # 20. Purchase -> Inventory -> Sales integration
    def test_purchase_completion_and_sale_stock_integration(self):

        # STEP 1: Create supplier
        supplier = Supplier.objects.create(
            pharmacy=self.pharmacy,
            name="Integration Test Supplier",
            phone="01911111111",
        )

        # STEP 2: Create purchase
        purchase_payload = {
            "supplier": supplier.id,
            "invoice_number": "INTEGRATION-PURCHASE-001",
            "items": [
                {
                    "medicine": self.medicine.id,
                    "batch_number": "INTEGRATION-BATCH-001",
                    "manufacturing_date": (
                        date.today() - timedelta(days=30)
                    ).isoformat(),
                    "expiry_date": (
                        date.today() + timedelta(days=365)
                    ).isoformat(),
                    "quantity": 20,
                    "purchase_price": "10.00",
                    "selling_price": "15.00",
                }
            ],
        }

        purchase_response = self.client.post(
            reverse("purchase-list"),
            purchase_payload,
            format="json",
        )

        self.assertEqual(
            purchase_response.status_code,
            201,
            purchase_response.data,
        )

        purchase_id = purchase_response.data["id"]
        purchase = Purchase.objects.get(id=purchase_id)

        self.assertEqual(purchase.status, "pending")
        self.assertEqual(
            purchase.total_amount,
            Decimal("200.00"),
        )

        # STEP 3: Stock must not increase before purchase completion
        self.assertFalse(
            MedicineBatch.objects.filter(
                medicine=self.medicine,
                batch_number="INTEGRATION-BATCH-001",
            ).exists()
        )

        # STEP 4: Complete purchase
        complete_response = self.client.post(
            reverse(
                "purchase-complete",
                kwargs={"pk": purchase_id},
            ),
            {},
            format="json",
        )

        self.assertEqual(
            complete_response.status_code,
            200,
            complete_response.data,
        )

        purchase.refresh_from_db()
        self.assertEqual(purchase.status, "completed")

        # STEP 5: Verify inventory was increased
        purchased_batch = MedicineBatch.objects.get(
            medicine=self.medicine,
            batch_number="INTEGRATION-BATCH-001",
        )

        self.assertEqual(purchased_batch.quantity, 20)
        self.assertEqual(
            purchased_batch.purchase_price,
            Decimal("10.00"),
        )
        self.assertEqual(
            purchased_batch.selling_price,
            Decimal("15.00"),
        )

        # STEP 6: Sell 5 units from the purchased batch
        sale_payload = self.get_payload(
            batch=purchased_batch,
            quantity=5,
            invoice="INTEGRATION-SALE-001",
        )

        sale_response = self.client.post(
            self.sale_url,
            sale_payload,
            format="json",
        )

        self.assertEqual(
            sale_response.status_code,
            201,
            sale_response.data,
        )

        # STEP 7: Verify sale details
        sale = Sale.objects.get(
            invoice_number="INTEGRATION-SALE-001"
        )

        self.assertEqual(sale.pharmacy, self.pharmacy)

        sale_item = sale.items.get()

        self.assertEqual(sale_item.medicine, self.medicine)
        self.assertEqual(sale_item.batch, purchased_batch)
        self.assertEqual(sale_item.quantity, 5)
        self.assertEqual(
            sale_item.unit_price,
            Decimal("15.00"),
        )
        self.assertEqual(
            sale_item.subtotal,
            Decimal("75.00"),
        )
        self.assertEqual(
            sale.total_amount,
            Decimal("75.00"),
        )

        # STEP 8: Verify final stock
        purchased_batch.refresh_from_db()
        self.assertEqual(purchased_batch.quantity, 15)

        # Original batch must remain unchanged
        self.batch.refresh_from_db()
        self.assertEqual(self.batch.quantity, 100)

        # Purchase must remain completed
        purchase.refresh_from_db()
        self.assertEqual(purchase.status, "completed")


        # STEP 9: Verify Monthly Sales Report
        monthly_sales_response = self.client.get(
            reverse("monthly-sales-report")
        )

        self.assertEqual(
            monthly_sales_response.status_code,
            200,
            monthly_sales_response.data,
        )

        monthly_sales = monthly_sales_response.data[0]

        self.assertEqual(monthly_sales["total_sales"], 1)
        self.assertEqual(
            monthly_sales["total_revenue"],
            Decimal("75.00"),
        )
        self.assertEqual(
            monthly_sales["total_items_sold"],
            5,
        )

        # STEP 10: Verify Stock Report
        stock_response = self.client.get(
            reverse("stock-report")
        )

        self.assertEqual(
            stock_response.status_code,
            200,
            stock_response.data,
        )

        self.assertEqual(
            stock_response.data["total_medicines"],
            1,
        )
        self.assertEqual(
            stock_response.data["total_stock_quantity"],
            115,
        )

        # STEP 11: Verify Purchase Report
        purchase_report_response = self.client.get(
            reverse("purchase-report")
        )

        self.assertEqual(
            purchase_report_response.status_code,
            200,
            purchase_report_response.data,
        )

        self.assertEqual(
            purchase_report_response.data["total_purchases"],
            1,
        )
        self.assertEqual(
            purchase_report_response.data["completed_purchases"],
            1,
        )
        self.assertEqual(
            purchase_report_response.data["completed_purchase_amount"],
            Decimal("200.00"),
        )

        # STEP 12: Verify Profit Report
        profit_response = self.client.get(
            reverse("profit-report")
        )

        self.assertEqual(
            profit_response.status_code,
            200,
            profit_response.data,
        )

        self.assertEqual(
            profit_response.data["total_revenue"],
            Decimal("75.00"),
        )
        self.assertEqual(
            profit_response.data["total_cost"],
            Decimal("50.00"),
        )
        self.assertEqual(
            profit_response.data["gross_profit"],
            Decimal("25.00"),
        )


class SalesConcurrencyTests(TransactionTestCase):
    """Verify that concurrent sale requests cannot oversell a batch."""

    reset_sequences = True

    def setUp(self):
        self.pharmacy = Pharmacy.objects.create(
            name="Concurrency Test Pharmacy",
            owner_name="Concurrency Owner",
            email="concurrency@test.com",
            phone="01811111111",
            address="Dhaka",
            status="approved",
            is_verified=True,
            is_active=True,
        )

        self.owner = User.objects.create_user(
            username="concurrency_owner",
            password="TestPassword123!",
            role="pharmacy_owner",
            pharmacy=self.pharmacy,
        )

        self.medicine = Medicine.objects.create(
            pharmacy=self.pharmacy,
            name="Concurrency Test Medicine",
            generic_name="Test Generic",
            brand_name="Test Brand",
            category="Tablet",
            unit_price=Decimal("10.00"),
            reorder_level=2,
        )

        self.batch = MedicineBatch.objects.create(
            medicine=self.medicine,
            batch_number="CONCURRENCY-BATCH-001",
            manufacturing_date=date.today() - timedelta(days=30),
            expiry_date=date.today() + timedelta(days=365),
            quantity=5,
            purchase_price=Decimal("5.00"),
            selling_price=Decimal("10.00"),
        )

        self.sale_url = reverse("sale-list")

    def make_concurrent_sale(
        self,
        invoice_number,
        barrier,
        quantity=4,
    ):
        # Each worker must use its own database connection.
        close_old_connections()

        try:
            user = User.objects.get(pk=self.owner.pk)
            client = APIClient()
            client.force_authenticate(user=user)

            payload = {
                "invoice_number": invoice_number,
                "customer_name": "Concurrent Customer",
                "payment_method": "cash",
                "items": [
                    {
                        "medicine": self.medicine.pk,
                        "batch": self.batch.pk,
                        "quantity": quantity,
                    }
                ],
            }

            # Release both workers at approximately the same time.
            barrier.wait(timeout=20)

            response = client.post(
                self.sale_url,
                payload,
                format="json",
            )
            return response.status_code

        finally:
            close_old_connections()

    def test_concurrent_sales_cannot_oversell_stock(self):
        barrier = Barrier(2)

        with ThreadPoolExecutor(max_workers=2) as executor:
            future_one = executor.submit(
                self.make_concurrent_sale,
                "CONCURRENT-SALE-001",
                barrier,
            )
            future_two = executor.submit(
                self.make_concurrent_sale,
                "CONCURRENT-SALE-002",
                barrier,
            )

            status_one = future_one.result(timeout=60)
            status_two = future_two.result(timeout=60)

        statuses = [status_one, status_two]

        self.assertEqual(
            statuses.count(201),
            1,
            f"Expected exactly one successful sale; received {statuses}",
        )
        self.assertEqual(
            statuses.count(400),
            1,
            f"Expected exactly one rejected sale; received {statuses}",
        )

        self.batch.refresh_from_db()
        self.assertEqual(self.batch.quantity, 1)
        self.assertGreaterEqual(self.batch.quantity, 0)

        self.assertEqual(Sale.objects.count(), 1)
        self.assertEqual(SaleItem.objects.count(), 1)

    def test_concurrent_sales_with_same_invoice_number(self):
        """Only one simultaneous request may create a given invoice."""
        barrier = Barrier(2)

        with ThreadPoolExecutor(max_workers=2) as executor:
            future_one = executor.submit(
                self.make_concurrent_sale,
                "DUPLICATE-CONCURRENT-001",
                barrier,
                1,
            )
            future_two = executor.submit(
                self.make_concurrent_sale,
                "DUPLICATE-CONCURRENT-001",
                barrier,
                1,
            )

            status_one = future_one.result(timeout=60)
            status_two = future_two.result(timeout=60)

        statuses = [status_one, status_two]

        self.assertEqual(
            statuses.count(201),
            1,
            f"Expected exactly one successful sale; received {statuses}",
        )
        self.assertEqual(
            statuses.count(400),
            1,
            f"Expected exactly one duplicate invoice rejection; received {statuses}",
        )

        self.assertEqual(
            Sale.objects.filter(
                pharmacy=self.pharmacy,
                invoice_number="DUPLICATE-CONCURRENT-001",
            ).count(),
            1,
        )

        self.assertEqual(Sale.objects.count(), 1)
        self.assertEqual(SaleItem.objects.count(), 1)

        self.batch.refresh_from_db()
        self.assertEqual(self.batch.quantity, 4)

