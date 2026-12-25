
from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import (
    PharmacyViewSet,
    PharmacyAuditLogViewSet,
)


router = DefaultRouter()

router.register(
    r'pharmacies',
    PharmacyViewSet,
    basename='pharmacy'
)


urlpatterns = [
    path(
        'pharmacies/audit-logs/',
        PharmacyAuditLogViewSet.as_view({'get': 'list'}),
        name='pharmacy-audit-log-list',
    ),
    path('', include(router.urls)),
]
