
from datetime import timedelta

from django.db.models import Sum, Q
from django.utils import timezone

from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.db.models.functions import TruncDate

from pharmacy.permissions import ApprovedPharmacyPermission

from medicines.models import Medicine, MedicineBatch
from customers.models import Customer
from suppliers.models import Supplier
from sales.models import Sale

# ==========================================
# Dashboard Role Access Configuration
# ==========================================

OPERATIONAL_ROLES = {
    "pharmacy_owner",
    "manager",
    "pharmacist",
    "cashier",
    "inventory_manager",
    "accountant",
}

SALES_ROLES = {
    "pharmacy_owner",
    "manager",
    "pharmacist",
    "cashier",
    "accountant",
}

CUSTOMER_ROLES = {
    "pharmacy_owner",
    "manager",
    "pharmacist",
    "cashier",
}

SUPPLIER_ROLES = {
    "pharmacy_owner",
    "manager",
    "inventory_manager",
}

INVENTORY_ALERT_ROLES = {
    "pharmacy_owner",
    "manager",
    "pharmacist",
    "inventory_manager",
}


class DashboardView(APIView):

    permission_classes = [
        IsAuthenticated,
        ApprovedPharmacyPermission,
    ]

    def get(self, request):

        pharmacy_id = request.user.pharmacy_id

        today = timezone.localdate()
        next_30_days = today + timedelta(days=30)

        # ==========================================
        # 1. Medicines
        # ==========================================

        medicines = Medicine.objects.filter(
            pharmacy_id=pharmacy_id,
            is_active=True,
        )

        total_medicines = medicines.count()

        # ==========================================
        # 2. Customers and Suppliers
        # ==========================================

        total_customers = Customer.objects.filter(
            pharmacy_id=pharmacy_id,
            is_active=True,
        ).count()

        total_suppliers = Supplier.objects.filter(
            pharmacy_id=pharmacy_id
        ).count()

        # ==========================================
        # 3. Stock Calculation
        # ==========================================

        medicine_stock = medicines.annotate(
            current_stock=Sum(
                'batches__quantity',
                filter=Q(
                    batches__is_active=True,
                    batches__expiry_date__gte=today,
                ),
            )
        )

        total_stock = 0
        total_stock_value = 0
        low_stock_count = 0

        for medicine in medicine_stock:

            current_stock = medicine.current_stock or 0

            total_stock += current_stock

            total_stock_value += (
                medicine.unit_price * current_stock
            )

            if current_stock <= medicine.reorder_level:
                low_stock_count += 1

        # ==========================================
        # 4. Batch Expiry Alerts
        # ==========================================

        batches = MedicineBatch.objects.filter(
            medicine__pharmacy_id=pharmacy_id,
            medicine__is_active=True,
            is_active=True,
            quantity__gt=0,
        )

        expired_count = batches.filter(
            expiry_date__lt=today
        ).count()

        expiring_soon_count = batches.filter(
            expiry_date__gte=today,
            expiry_date__lte=next_30_days,
        ).count()

        # ==========================================
        # 5. Sales Summary
        # ==========================================

        sales = Sale.objects.filter(
            pharmacy_id=pharmacy_id
        )

        total_sales = sales.count()

        total_revenue = sales.aggregate(
            total=Sum('total_amount')
        )['total'] or 0

        # ==========================================
        # 6. Today's Sales
        # ==========================================

        today_sales = sales.filter(
            created_at__date=today
        )

        today_revenue = today_sales.aggregate(
            total=Sum('total_amount')
        )['total'] or 0

                # ==========================================
        # 7. Last 7 Days Sales Performance
        # ==========================================

        seven_days_ago = today - timedelta(days=6)

        sales_performance = (
            sales.filter(
                created_at__date__gte=seven_days_ago,
                created_at__date__lte=today,
            )
            .annotate(
                date=TruncDate('created_at')
            )
            .values('date')
            .annotate(
                total_sales=Sum('total_amount'),
            )
            .order_by('date')
        )

        sales_performance_data = {
            str(item['date']): {
                'revenue': float(item['total_sales'] or 0),
            }
            for item in sales_performance
        }

        last_7_days_data = []

        for i in range(7):
            current_date = seven_days_ago + timedelta(days=i)

            last_7_days_data.append({
                'date': str(current_date),
                'sales': sales.filter(
                    created_at__date=current_date
                ).count(),
                'revenue': sales_performance_data.get(
                    str(current_date),
                    {}
                ).get('revenue', 0),
            })

        # ==========================================
        # 7. Recent Sales (Latest 5)
        # ==========================================

        recent_sales = sales.order_by(
            '-created_at',
            '-id',
        )[:5]

        recent_sales_data = []

        for sale in recent_sales:

            recent_sales_data.append({
                'id': sale.id,
                'invoice_number': sale.invoice_number,
                'customer_name': sale.customer_name,
                'total_amount': sale.total_amount,
                'payment_method': sale.payment_method,
                'created_at': sale.created_at,
            })
        # ==========================================
        # 8. Role-Based Dashboard Response
        # ==========================================

        role = request.user.role

        # Base summary: available to all operational roles
        summary = {
            'total_medicines': total_medicines,
            'total_stock': total_stock,
            'total_stock_value': total_stock_value,
        }

        # Customer information
        if role in CUSTOMER_ROLES:
            summary['total_customers'] = total_customers

        # Supplier information
        if role in SUPPLIER_ROLES:
            summary['total_suppliers'] = total_suppliers

        # Sales information
        if role in SALES_ROLES:
            summary.update({
                'total_sales': total_sales,
                'total_revenue': total_revenue,
                'today_sales': today_sales.count(),
                'today_revenue': today_revenue,
            })

        # Inventory alerts
        inventory_alerts = {}

        if role in INVENTORY_ALERT_ROLES:
            inventory_alerts = {
                'low_stock_count': low_stock_count,
                'expired_batches_count': expired_count,
                'expiring_soon_batches_count': expiring_soon_count,
            }

        # Sales analytics
        response_sales_performance = (
            last_7_days_data
            if role in SALES_ROLES
            else []
        )

        response_recent_sales = (
            recent_sales_data
            if role in SALES_ROLES
            else []
        )

        return Response({
            'summary': summary,
            'inventory_alerts': inventory_alerts,
            'sales_performance': response_sales_performance,
            'recent_sales': response_recent_sales,
        })