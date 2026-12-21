
from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import (
    MedicineViewSet,
    MedicineBatchViewSet,
    ExpiryAlertView,
    LowStockAlertView,
)

router = DefaultRouter()

router.register(
    r"medicines",
    MedicineViewSet,
    basename="medicine",
)

router.register(
    r"medicine-batches",
    MedicineBatchViewSet,
    basename="medicine-batch",
)

urlpatterns = [
    path(
        "expiry-alerts/",
        ExpiryAlertView.as_view(),
        name="expiry-alerts",
    ),
    path(
        "low-stock-alerts/",
        LowStockAlertView.as_view(),
        name="low-stock-alerts",
    ),
    path("", include(router.urls)),
]
