
from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import (
    SaleViewSet,
    SalesSummaryView,
    DailySalesReportView,
    DateRangeSalesReportView,
    PaymentMethodReportView,
)


router = DefaultRouter()

router.register(
    r'sales',
    SaleViewSet,
    basename='sale'
)


urlpatterns = [
    path(
        'sales-summary/',
        SalesSummaryView.as_view(),
        name='sales-summary'
    ),

    path(
        'daily-sales-report/',
        DailySalesReportView.as_view(),
        name='daily-sales-report'
    ),

    path(
        'sales-report/',
        DateRangeSalesReportView.as_view(),
        name='sales-report'
    ),

    path(
        'payment-method-report/',
        PaymentMethodReportView.as_view(),
        name='payment-method-report'
    ),

    path('', include(router.urls)),
]
