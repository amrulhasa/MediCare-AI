
from django.urls import path

from .views import (
    MonthlySalesReportView,
    DailySalesReportView,
    StockReportView,
    PurchaseReportView,
    ProfitReportView,
    TopSellingMedicinesReportView,
    SalesTrendReportView,
)


urlpatterns = [
    path(
        'monthly-sales-report/',
        MonthlySalesReportView.as_view(),
        name='monthly-sales-report'
    ),
    path(
        'stock-report/',
        StockReportView.as_view(),
        name='stock-report'
    ),
    path(
        'purchase-report/',
        PurchaseReportView.as_view(),
        name='purchase-report'
    ),
    path(
        'profit-report/',
        ProfitReportView.as_view(),
        name='profit-report'
    ),
    path(
        'top-selling-medicines/',
        TopSellingMedicinesReportView.as_view(),
        name='top-selling-medicines'
    ),
    path(
        'sales-trend-report/',
        SalesTrendReportView.as_view(),
        name='sales-trend-report'
    ),

        path(
        'daily-sales-report/',
        DailySalesReportView.as_view(),
        name='daily-sales-report'
    ),
]
