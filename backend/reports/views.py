from datetime import datetime
from decimal import Decimal
from rest_framework.views import APIView
from rest_framework.response import Response

from django.db.models import (
    Sum,
    Count,
    Q,
    F,
    DecimalField,
    ExpressionWrapper,
)
from django.db.models.functions import TruncMonth
from django.utils import timezone

from reports.permissions import ReportPermission

from sales.models import Sale, SaleItem
from medicines.models import Medicine
from purchases.models import Purchase


# ==========================================
# 1. Monthly Sales Report
# ==========================================


class MonthlySalesReportView(APIView):

    permission_classes = [ReportPermission]
    report_type = 'monthly_sales'

    def get(self, request):

        pharmacy_id = request.user.pharmacy_id

        # Aggregate sales independently.
        monthly_report = (
            Sale.objects
            .filter(pharmacy_id=pharmacy_id)
            .annotate(month=TruncMonth('created_at'))
            .values('month')
            .annotate(
                total_sales=Count('id'),
                total_revenue=Sum('total_amount'),
            )
            .order_by('month')
        )

        # Aggregate item quantities separately to avoid JOIN duplication.
        monthly_items = (
            SaleItem.objects
            .filter(sale__pharmacy_id=pharmacy_id)
            .annotate(month=TruncMonth('sale__created_at'))
            .values('month')
            .annotate(
                total_items_sold=Sum('quantity'),
            )
        )

        items_by_month = {
            item['month']: item['total_items_sold'] or 0
            for item in monthly_items
        }

        report = []

        for item in monthly_report:

            month = item['month']

            report.append({
                'month': month.strftime('%Y-%m'),
                'total_sales': item['total_sales'],
                'total_revenue': item['total_revenue'] or 0,
                'total_items_sold': items_by_month.get(month, 0),
            })

        return Response(report)



# ==========================================
# 2. Stock Report
# ==========================================

class StockReportView(APIView):

    permission_classes = [ReportPermission]
    report_type = 'stock'

    def get(self, request):

        today = timezone.localdate()

        medicines = Medicine.objects.filter(
            pharmacy_id=request.user.pharmacy_id,
            is_active=True,
        ).annotate(
            current_stock=Sum(
                'batches__quantity',
                filter=Q(
                    batches__is_active=True,
                    batches__expiry_date__gte=today,
                ),
            ),
            expired_stock=Sum(
                'batches__quantity',
                filter=Q(
                    batches__is_active=True,
                    batches__expiry_date__lt=today,
                ),
            ),
            inventory_cost=Sum(
                ExpressionWrapper(
                    F('batches__quantity') * F('batches__purchase_price'),
                    output_field=DecimalField(
                        max_digits=14,
                        decimal_places=2,
                    ),
                ),
                filter=Q(
                    batches__is_active=True,
                    batches__expiry_date__gte=today,
                ),
            ),
        )

        total_medicines = medicines.count()

        total_stock = 0
        low_stock_count = 0
        expired_stock = 0

        stock_value = 0
        inventory_cost_value = 0

        low_stock_medicines = []

        for medicine in medicines:

            current_stock = medicine.current_stock or 0
            expired_quantity = medicine.expired_stock or 0
            batch_cost = medicine.inventory_cost or 0

            total_stock += current_stock
            expired_stock += expired_quantity

            if current_stock <= medicine.reorder_level:

                low_stock_count += 1

                low_stock_medicines.append({
                    'medicine_name': medicine.name,
                    'current_stock': current_stock,
                    'reorder_level': medicine.reorder_level,
                })

            # Potential selling value
            stock_value += (
                current_stock * medicine.unit_price
            )

            # Actual purchase-cost value
            inventory_cost_value += batch_cost

        return Response({
            'total_medicines': total_medicines,
            'total_stock_quantity': total_stock,

            'low_stock_medicines_count': low_stock_count,
            'low_stock_medicines': low_stock_medicines,

            'expired_stock_quantity': expired_stock,

            'available_stock_value': round(stock_value, 2),
            'inventory_cost_value': round(
                inventory_cost_value,
                2,
            ),
        })


# ==========================================
# 3. Purchase Report
# ==========================================

class PurchaseReportView(APIView):

    permission_classes = [ReportPermission]
    report_type = 'purchase'

    def get(self, request):

        purchases = Purchase.objects.filter(
            pharmacy_id=request.user.pharmacy_id
        )

        # ----------------------------------
        # Overall Purchase Summary
        # ----------------------------------

        report = purchases.aggregate(
            total_purchases=Count('id'),
            total_purchase_amount=Sum('total_amount'),

            completed_purchases=Count(
                'id',
                filter=Q(status='completed'),
            ),
            completed_purchase_amount=Sum(
                'total_amount',
                filter=Q(status='completed'),
            ),

            pending_purchases=Count(
                'id',
                filter=Q(status='pending'),
            ),
            pending_purchase_amount=Sum(
                'total_amount',
                filter=Q(status='pending'),
            ),

            cancelled_purchases=Count(
                'id',
                filter=Q(status='cancelled'),
            ),
            cancelled_purchase_amount=Sum(
                'total_amount',
                filter=Q(status='cancelled'),
            ),
        )

        # ----------------------------------
        # Supplier-wise Purchase Summary
        # ----------------------------------

        supplier_summary = (
            purchases
            .values(
                'supplier_id',
                'supplier__name',
            )
            .annotate(
                total_purchases=Count('id'),
                total_purchase_amount=Sum('total_amount'),
            )
            .order_by('-total_purchase_amount')
        )

        # ----------------------------------
        # Purchase Transaction Details
        # ----------------------------------

        purchase_details = (
            purchases
            .select_related(
                'supplier',
                'purchased_by',
            )
            .values(
                'id',
                'invoice_number',
                'supplier__name',
                'purchased_by__username',
                'purchase_date',
                'status',
                'total_amount',
            )
            .order_by('-created_at')
        )

        return Response({
            'total_purchases': report['total_purchases'],
            'total_purchase_amount': (
                report['total_purchase_amount'] or 0
            ),

            'completed_purchases': report['completed_purchases'],
            'completed_purchase_amount': (
                report['completed_purchase_amount'] or 0
            ),

            'pending_purchases': report['pending_purchases'],
            'pending_purchase_amount': (
                report['pending_purchase_amount'] or 0
            ),

            'cancelled_purchases': report['cancelled_purchases'],
            'cancelled_purchase_amount': (
                report['cancelled_purchase_amount'] or 0
            ),

            'supplier_summary': list(supplier_summary),
            'details': list(purchase_details),
        })


# ==========================================
# 4. Profit Report
# ==========================================

class ProfitReportView(APIView):

    permission_classes = [ReportPermission]
    report_type = 'profit'

    def get(self, request):

        sale_items = SaleItem.objects.filter(
            sale__pharmacy_id=request.user.pharmacy_id
        )

        report = sale_items.aggregate(
            total_revenue=Sum('subtotal'),

            total_cost=Sum(
                ExpressionWrapper(
                    F('purchase_price') * F('quantity'),
                    output_field=DecimalField(
                        max_digits=14,
                        decimal_places=2,
                    ),
                )
            ),

            missing_cost_items=Count(
                'id',
                filter=Q(purchase_price__isnull=True),
            ),
        )

        total_revenue = report['total_revenue'] or 0
        total_cost = report['total_cost'] or 0

        gross_profit = total_revenue - total_cost

        return Response({
            'total_revenue': total_revenue,
            'total_cost': total_cost,
            'gross_profit': gross_profit,
            'missing_cost_items': report['missing_cost_items'],
        })


# ==========================================
# 5. Top Selling Medicines Report
# ==========================================

class TopSellingMedicinesReportView(APIView):

    permission_classes = [ReportPermission]
    report_type = 'top_selling'

    def get(self, request):

        report = (
            SaleItem.objects
            .filter(
                sale__pharmacy_id=request.user.pharmacy_id
            )
            .values(
                'medicine__id',
                'medicine__name',
            )
            .annotate(
                total_quantity_sold=Sum('quantity'),
                total_revenue=Sum('subtotal'),
                total_sales=Count('sale', distinct=True),
            )
            .order_by(
                '-total_quantity_sold',
                '-total_revenue',
            )[:10]
        )

        return Response(report)


# ==========================================
# 6. Sales Trend Report
# ==========================================

class SalesTrendReportView(APIView):

    permission_classes = [ReportPermission]
    report_type = 'sales_trend'

    def get(self, request):

        sales = Sale.objects.filter(
            pharmacy_id=request.user.pharmacy_id
        )

        report = (
            sales
            .values('created_at__date')
            .annotate(
                total_sales=Count('id'),
                total_revenue=Sum('total_amount'),
            )
            .order_by('created_at__date')
        )

        return Response([
            {
                'date': item['created_at__date'],
                'total_sales': item['total_sales'],
                'total_revenue': item['total_revenue'] or 0,
            }
            for item in report
        ])

    # ==========================================
# 7. Daily Sales Report
# ==========================================

class DailySalesReportView(APIView):

    permission_classes = [ReportPermission]
    report_type = 'daily_sales'

    def get(self, request):

        date_string = request.query_params.get('date')

        if date_string:
            try:
                selected_date = datetime.strptime(
                    date_string,
                    '%Y-%m-%d'
                ).date()

                if selected_date.isoformat() != date_string:
                    raise ValueError

            except ValueError:
                return Response(
                    {
                        'error': 'Invalid date format. Use YYYY-MM-DD.'
                    },
                    status=400
                )

        else:
            selected_date = timezone.localdate()

        pharmacy_id = request.user.pharmacy_id

        sales = Sale.objects.filter(
            pharmacy_id=pharmacy_id,
            created_at__date=selected_date
        )

        summary = sales.aggregate(
            total_sales=Count('id'),
            total_revenue=Sum('total_amount')
        )

        total_sales = summary['total_sales'] or 0
        total_revenue = summary['total_revenue'] or Decimal('0.00')

        items_summary = SaleItem.objects.filter(
            sale__pharmacy_id=pharmacy_id,
            sale__created_at__date=selected_date
        ).aggregate(
            total_items_sold=Sum('quantity')
        )

        total_items_sold = (
            items_summary['total_items_sold'] or 0
        )

        average_sale_value = (
            total_revenue / total_sales
            if total_sales
            else Decimal('0.00')
        )

        sale_details = sales.select_related(
            'sold_by'
        ).order_by('-created_at')

        details = []

        for sale in sale_details:

            local_created_at = timezone.localtime(
                sale.created_at
            )

            details.append({
                'invoice_number': sale.invoice_number,
                'customer_name': sale.customer_name or '',
                'cashier_username': sale.sold_by.username,
                'time': local_created_at.strftime('%I:%M:%S %p'),
                'payment_method': sale.payment_method,
                'amount': sale.total_amount,
            })

        return Response({
            'date': selected_date.isoformat(),
            'summary': {
                'total_sales': total_sales,
                'total_revenue': total_revenue,
                'total_items_sold': total_items_sold,
                'average_sale_value': average_sale_value,
            },
            'details': details,
        })
