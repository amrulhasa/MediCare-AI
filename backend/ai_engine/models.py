
from django.db import models
from django.db.models import Q

from pharmacy.models import Pharmacy
from medicines.models import Medicine


class MedicineDemandForecast(models.Model):

    pharmacy = models.ForeignKey(
        Pharmacy,
        on_delete=models.PROTECT,
        related_name='demand_forecasts'
    )

    medicine = models.ForeignKey(
        Medicine,
        on_delete=models.PROTECT,
        related_name='demand_forecasts'
    )

    forecast_month = models.DateField()

    predicted_quantity = models.PositiveIntegerField()

    model_name = models.CharField(
        max_length=100,
        default='3-Month Moving Average'
    )

    generated_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-forecast_month']

        constraints = [
            models.UniqueConstraint(
                fields=['pharmacy', 'medicine', 'forecast_month'],
                name='unique_pharmacy_medicine_forecast_month'
            ),
            models.CheckConstraint(
                condition=Q(predicted_quantity__gte=0),
                name='forecast_quantity_nonnegative'
            ),
        ]

        indexes = [
            models.Index(
                fields=['pharmacy', 'forecast_month'],
                name='forecast_pharmacy_month_idx'
            ),
        ]

    def clean(self):
        super().clean()

        if (
            self.pharmacy_id
            and self.medicine_id
            and self.medicine.pharmacy_id != self.pharmacy_id
        ):
            from django.core.exceptions import ValidationError

            raise ValidationError({
                'medicine': (
                    'Medicine must belong to the selected pharmacy.'
                )
            })

    def __str__(self):
        return f"{self.medicine.name} - {self.forecast_month}"
