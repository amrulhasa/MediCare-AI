
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from accounts.urls import SecureTokenRefreshView
from accounts.views import VerifiedLoginView
from django.http import JsonResponse


urlpatterns = [
    path(
    '',
    lambda request: JsonResponse({
        "message": "MediCare AI Backend is running successfully.",
        "status": "OK",
        "project": "MediCare AI"
    }),
    name='home'
),
    path('admin/', admin.site.urls),

    path('api/', include('pharmacy.urls')),
    path('api/accounts/', include('accounts.urls')),
    path('api/', include('medicines.urls')),
    path('api/', include('sales.urls')),
    path('api/', include('customers.urls')),
    path('api/', include('suppliers.urls')),
    path('api/', include('purchases.urls')),
    path('api/', include('prescriptions.urls')),
    path('api/', include('notifications.urls')),
    path('api/reports/', include('reports.urls')),
    path('api/ai/', include('ai_engine.urls')),
    path('api/dashboard/', include('dashboard.urls')),
   path(
    'api/token/',
    VerifiedLoginView.as_view(),
    name='token_obtain_pair'
),
path(
    'api/token/refresh/',
    SecureTokenRefreshView.as_view(),
    name='legacy_token_refresh'
),

]

if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT
    )
