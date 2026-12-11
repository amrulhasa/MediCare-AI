
from django.db import models
from django.db.models import Q
from django.conf import settings
from django.core.exceptions import ValidationError

from pharmacy.models import Pharmacy
from customers.models import Customer


# =====================================
# PRESCRIPTION QUERYSET
# =====================================

class PrescriptionQuerySet(models.QuerySet):

    def delete(self):

        raise ValidationError(
            "Prescription records cannot be permanently deleted. "
            "Preserve prescription history."
        )


# =====================================
# PRESCRIPTION MODEL
# =====================================

class Prescription(models.Model):

    pharmacy = models.ForeignKey(
        Pharmacy,
        on_delete=models.PROTECT,
        related_name='prescriptions'
    )

    customer = models.ForeignKey(
        Customer,
        on_delete=models.PROTECT,
        related_name='prescriptions'
    )

    doctor_name = models.CharField(max_length=150)

    prescription_date = models.DateField()

    prescription_image = models.ImageField(
        upload_to='prescriptions/',
        blank=True,
        null=True
    )

    notes = models.TextField(
        blank=True,
        null=True
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='created_prescriptions'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    objects = PrescriptionQuerySet.as_manager()

    class Meta:

        ordering = [
            '-prescription_date',
            '-created_at',
        ]

        indexes = [
            models.Index(
                fields=[
                    'pharmacy',
                    '-prescription_date',
                    '-created_at',
                ],
                name='presc_pharm_date_created_idx'
            ),
        ]

    def delete(self, *args, **kwargs):

        raise ValidationError(
            "Prescription records cannot be permanently deleted. "
            "Preserve prescription history."
        )

    def __str__(self):

        return f"{self.customer.name} - {self.doctor_name}"


# =====================================
# PRESCRIPTION ITEM MODEL
# =====================================

class PrescriptionItem(models.Model):

    prescription = models.ForeignKey(
        Prescription,
        on_delete=models.CASCADE,
        related_name='items'
    )

    medicine_name = models.CharField(max_length=200)

    dosage = models.CharField(max_length=100)

    duration = models.CharField(
        max_length=100,
        blank=True,
        null=True
    )

    quantity = models.PositiveIntegerField(default=1)

    instructions = models.TextField(
        blank=True,
        null=True
    )

    class Meta:

        constraints = [
            models.CheckConstraint(
                condition=Q(quantity__gt=0),
                name='prescription_item_quantity_gt_zero',
            ),
        ]

    def __str__(self):

        return self.medicine_name


# =====================================
# PRESCRIPTION REVISION QUERYSET
# =====================================

class PrescriptionRevisionQuerySet(models.QuerySet):

    def update(self, **kwargs):

        raise ValidationError(
            "Prescription revision history cannot be modified."
        )

    def delete(self):

        raise ValidationError(
            "Prescription revision history cannot be deleted."
        )

    def bulk_update(self, objs, fields, batch_size=None):

        raise ValidationError(
            "Prescription revision history cannot be modified."
        )

    def bulk_create(
        self,
        objs,
        batch_size=None,
        ignore_conflicts=False,
        update_conflicts=False,
        update_fields=None,
        unique_fields=None,
    ):

        raise ValidationError(
            "Prescription revisions must be created individually "
            "through the approved audit workflow."
        )


# =====================================
# PRESCRIPTION REVISION MODEL
# =====================================

class PrescriptionRevision(models.Model):
    """
    Stores immutable before-and-after snapshots
    of prescription updates.

    Existing revisions cannot be modified or deleted
    through normal Django model and ORM operations.
    """

    prescription = models.ForeignKey(
        Prescription,
        on_delete=models.PROTECT,
        related_name='revisions'
    )

    revision_number = models.PositiveIntegerField()

    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='prescription_revisions'
    )

    changed_at = models.DateTimeField(auto_now_add=True)

    change_reason = models.TextField(
        blank=True,
        null=True
    )

    before_data = models.JSONField()

    after_data = models.JSONField()

    objects = PrescriptionRevisionQuerySet.as_manager()

    class Meta:

        ordering = [
            '-revision_number',
            '-changed_at',
        ]

        constraints = [

            models.UniqueConstraint(
                fields=[
                    'prescription',
                    'revision_number',
                ],
                name='unique_prescription_revision_number'
            ),

            models.CheckConstraint(
                condition=Q(revision_number__gt=0),
                name='prescription_revision_number_gt_zero'
            ),

        ]

        indexes = [
            models.Index(
                fields=[
                    'prescription',
                    '-changed_at',
                ],
                name='presc_revision_date_idx'
            ),
        ]

    def save(self, *args, **kwargs):

        # Existing revisions cannot be updated.
        if self.pk and type(self).objects.filter(
            pk=self.pk
        ).exists():

            raise ValidationError(
                "Prescription revision history is immutable."
            )

        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):

        raise ValidationError(
            "Prescription revision history cannot be deleted."
        )

    def __str__(self):

        return (
            f"Prescription #{self.prescription_id} "
            f"- Revision {self.revision_number}"
        )
