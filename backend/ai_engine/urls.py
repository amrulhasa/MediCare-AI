
from django.urls import path

from .views import (
    MedicineDemandPredictionView,
    MedicineDemandHistoryView,
    ExpiryRiskAnalysisView,
    SlowMovingMedicineView,
    OverstockMedicineView,
    LowStockRiskView,
    BusinessAssistantView,
)


urlpatterns = [

    path(
        'demand-prediction/',
        MedicineDemandPredictionView.as_view(),
        name='demand-prediction'
    ),

    path(
        'demand-prediction-history/',
        MedicineDemandHistoryView.as_view(),
        name='demand-prediction-history'
    ),

    path(
        'expiry-risk-analysis/',
        ExpiryRiskAnalysisView.as_view(),
        name='expiry-risk-analysis'
    ),

    path(
        'slow-moving-medicines/',
        SlowMovingMedicineView.as_view(),
        name='slow-moving-medicines'
    ),

    path(
        'overstock-medicines/',
        OverstockMedicineView.as_view(),
        name='overstock-medicines'
    ),

    path(
        'low-stock-risks/',
        LowStockRiskView.as_view(),
        name='low-stock-risks'
    ),

    path(
        'business-assistant/',
        BusinessAssistantView.as_view(),
        name='business-assistant'
    ),

]
