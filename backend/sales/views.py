
from datetime import date

from django.db.models import Sum, Count
from django.utils import timezone

from rest_framework import viewsets, mixins, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from rest_framework.response import Response

from pharmacy.permissions import ApprovedPharmacyPermission

from .models import Sale, SaleItem
from .serializers import SaleSerializer
from .permissions import SalePermission


class SaleViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    viewsets.GenericViewSet
):

    serializer_class = SaleSerializer

    permission_classes = [
        IsAuthenticated,
        ApprovedPharmacyPermission,
        SalePermission,
    ]

    def get_queryset(self):

        return Sale.objects.filter(
            pharmacy_id=self.request.user.pharmacy_id
        ).select_related(
            'sold_by'
        ).prefetch_related(
            'items__medicine',
            'items__batch',
        )


class SalesSummaryView(APIView):

    permission_classes = [
        IsAuthenticated,
        ApprovedPharmacyPermission,
        SalePermission,
    ]

    def get(self, request):

        pharmacy_id = request.user.pharmacy_id

        sales = Sale.objects.filter(
            pharmacy_id=pharmacy_id
        )

        report = sales.aggregate(
            total_sales=Count('id'),
            total_revenue=Sum('total_amount'),
        )

        total_items = SaleItem.objects.filter(
            sale__pharmacy_id=pharmacy_id
        ).aggregate(
            quantity=Sum('quantity')
        )['quantity'] or 0

        return Response({
            'total_sales': report['total_sales'],
            'total_revenue': report['total_revenue'] or 0,
            'total_items_sold': total_items,
        })


class DailySalesReportView(APIView):

    permission_classes = [
        IsAuthenticated,
        ApprovedPharmacyPermission,
        SalePermission,
    ]

    def get(self, request):

        today = timezone.localdate()
        pharmacy_id = request.user.pharmacy_id

        sales = Sale.objects.filter(
            pharmacy_id=pharmacy_id,
            created_at__date=today,
        )

        report = sales.aggregate(
            total_sales=Count('id'),
            total_revenue=Sum('total_amount'),
        )

        total_items = SaleItem.objects.filter(
            sale__in=sales
        ).aggregate(
            quantity=Sum('quantity')
        )['quantity'] or 0

        return Response({
            'date': today,
            'total_sales': report['total_sales'],
            'total_revenue': report['total_revenue'] or 0,
            'total_items_sold': total_items,
        })


class DateRangeSalesReportView(APIView):

    permission_classes = [
        IsAuthenticated,
        ApprovedPharmacyPermission,
        SalePermission,
    ]

    def get(self, request):

        start_date_value = request.query_params.get('start_date')
        end_date_value = request.query_params.get('end_date')

        if not start_date_value or not end_date_value:
            return Response(
                {
                    'error': 'Both start_date and end_date are required.'
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            start_date = date.fromisoformat(start_date_value)
            end_date = date.fromisoformat(end_date_value)

        except ValueError:
            return Response(
                {
                    'error': 'Invalid date format. Use YYYY-MM-DD.'
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if start_date > end_date:
            return Response(
                {
                    'error': 'start_date cannot be later than end_date.'
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        pharmacy_id = request.user.pharmacy_id

        sales = Sale.objects.filter(
            pharmacy_id=pharmacy_id,
            created_at__date__range=(start_date, end_date),
        )

        report = sales.aggregate(
            total_sales=Count('id'),
            total_revenue=Sum('total_amount'),
        )

        total_items = SaleItem.objects.filter(
            sale__in=sales
        ).aggregate(
            quantity=Sum('quantity')
        )['quantity'] or 0

        return Response({
            'start_date': start_date,
            'end_date': end_date,
            'total_sales': report['total_sales'],
            'total_revenue': report['total_revenue'] or 0,
            'total_items_sold': total_items,
        })


class PaymentMethodReportView(APIView):

    permission_classes = [
        IsAuthenticated,
        ApprovedPharmacyPermission,
        SalePermission,
    ]

    def get(self, request):

        sales = Sale.objects.filter(
            pharmacy_id=request.user.pharmacy_id
        )

        payment_report = sales.values(
            'payment_method'
        ).annotate(
            total_sales=Count('id'),
            total_revenue=Sum('total_amount'),
        ).order_by('payment_method')

        report = [
            {
                'payment_method': item['payment_method'],
                'total_sales': item['total_sales'],
                'total_revenue': item['total_revenue'] or 0,
            }
            for item in payment_report
        ]

        return Response(report)
