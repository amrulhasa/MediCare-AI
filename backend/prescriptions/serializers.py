
import json
import warnings

from PIL import Image, UnidentifiedImageError

from django.db import transaction
from django.utils import timezone

from rest_framework import serializers

from .models import (
    Prescription,
    PrescriptionItem,
    PrescriptionRevision,
)


class PrescriptionItemSerializer(serializers.ModelSerializer):

    class Meta:
        model = PrescriptionItem

        fields = (
            'id',
            'medicine_name',
            'dosage',
            'duration',
            'quantity',
            'instructions',
        )

        read_only_fields = ('id',)

    def validate_medicine_name(self, value):

        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                "Medicine name cannot be empty."
            )

        return value

    def validate_dosage(self, value):

        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                "Dosage cannot be empty."
            )

        return value

    def validate_quantity(self, value):

        if value <= 0:
            raise serializers.ValidationError(
                "Medicine quantity must be greater than zero."
            )

        return value


class PrescriptionSerializer(serializers.ModelSerializer):

    items = PrescriptionItemSerializer(many=True)

    change_reason = serializers.CharField(
        required=False,
        allow_blank=True,
        write_only=True,
        trim_whitespace=True,
    )

    class Meta:
        model = Prescription

        fields = (
            'id',
            'customer',
            'doctor_name',
            'prescription_date',
            'prescription_image',
            'notes',
            'created_at',
            'items',
            'change_reason',
        )

        read_only_fields = (
            'id',
            'created_at',
        )

    # =====================================
    # MULTIPART JSON HANDLING
    # =====================================

    def to_internal_value(self, data):

        forbidden_fields = {
            'pharmacy',
            'created_by',
        }

        if hasattr(data, 'keys'):

            # Ownership fields cannot be modified during updates.
            if self.instance is not None:

                submitted_fields = forbidden_fields.intersection(
                    data.keys()
                )

                if submitted_fields:

                    raise serializers.ValidationError({
                        field: (
                            "This field cannot be modified by the client."
                        )
                        for field in submitted_fields
                    })

                # Original prescription image is immutable.
                if 'prescription_image' in data.keys():

                    raise serializers.ValidationError({
                        'prescription_image': (
                            "The original prescription image "
                            "cannot be replaced or removed."
                        )
                    })

            # Handle nested items submitted as JSON
            # through multipart/form-data.
            if isinstance(data.get('items'), str):

                try:

                    parsed_items = json.loads(
                        data.get('items')
                    )

                except (json.JSONDecodeError, TypeError):

                    raise serializers.ValidationError({
                        'items': 'Invalid JSON format.'
                    })

                if not isinstance(parsed_items, list):

                    raise serializers.ValidationError({
                        'items': 'Items must be a JSON list.'
                    })

                # Avoid QueryDict.copy().
                # It may deep-copy uploaded files and fail.
                mutable_data = {
                    key: data.get(key)
                    for key in data.keys()
                }

                mutable_data['items'] = parsed_items

                data = mutable_data

        return super().to_internal_value(data)

    # =====================================
    # FIELD VALIDATION
    # =====================================

    def validate_customer(self, value):

        request = self.context.get('request')

        if (
            request is None
            or not request.user.is_authenticated
        ):

            raise serializers.ValidationError(
                "Authenticated user is required."
            )

        if not request.user.pharmacy_id:

            raise serializers.ValidationError(
                "User must belong to a pharmacy."
            )

        if value.pharmacy_id != request.user.pharmacy_id:

            raise serializers.ValidationError(
                "Customer does not belong to your pharmacy."
            )

        if not value.is_active:

            raise serializers.ValidationError(
                "Archived customers cannot be used for prescriptions."
            )

        return value

    def validate_doctor_name(self, value):

        value = value.strip()

        if not value:

            raise serializers.ValidationError(
                "Doctor name cannot be empty."
            )

        return value

    def validate_prescription_date(self, value):

        if value > timezone.localdate():

            raise serializers.ValidationError(
                "Prescription date cannot be in the future."
            )

        return value

    def validate_prescription_image(self, value):

        # Image replacement/removal is prohibited during updates.
        if self.instance is not None:

            raise serializers.ValidationError(
                "The original prescription image "
                "cannot be replaced or removed."
            )

        if not value:
            return value

        max_size = 5 * 1024 * 1024

        if value.size > max_size:

            raise serializers.ValidationError(
                "Prescription image cannot exceed 5 MB."
            )

        max_pixels = 25_000_000

        try:

            # Treat decompression bomb warnings as errors.
            with warnings.catch_warnings():

                warnings.simplefilter(
                    'error',
                    Image.DecompressionBombWarning,
                )

                with Image.open(value) as image:

                    if image.format not in (
                        'JPEG',
                        'PNG',
                        'WEBP',
                    ):

                        raise serializers.ValidationError(
                            "Only JPEG, PNG and WEBP images are allowed."
                        )

                    width, height = image.size

                    if width <= 0 or height <= 0:

                        raise serializers.ValidationError(
                            "Invalid image dimensions."
                        )

                    if width * height > max_pixels:

                        raise serializers.ValidationError(
                            "Image dimensions are too large."
                        )

                    image.verify()

        except serializers.ValidationError:
            raise

        except (
            UnidentifiedImageError,
            Image.DecompressionBombError,
            Image.DecompressionBombWarning,
            OSError,
            ValueError,
        ):

            raise serializers.ValidationError(
                "Invalid or corrupted image file."
            )

        finally:

            if hasattr(value, 'seek'):
                value.seek(0)

        return value

    def validate_items(self, value):

        if not value:

            raise serializers.ValidationError(
                "At least one medicine item is required."
            )

        return value

    # =====================================
    # AUDIT SNAPSHOT
    # =====================================

    def get_prescription_snapshot(self, prescription):

        """
        Capture the complete prescription state.

        The snapshot is JSON-compatible and preserves
        the original prescription image reference.
        """

        items = prescription.items.all().order_by('id')

        return {
            'prescription_id': prescription.pk,

            'pharmacy_id': prescription.pharmacy_id,

            'customer_id': prescription.customer_id,

            'doctor_name': prescription.doctor_name,

            'prescription_date': (
                prescription.prescription_date.isoformat()
                if prescription.prescription_date
                else None
            ),

            'prescription_image': (
                prescription.prescription_image.name
                if prescription.prescription_image
                else None
            ),

            'notes': prescription.notes,

            'created_by_id': prescription.created_by_id,

            'created_at': (
                prescription.created_at.isoformat()
                if prescription.created_at
                else None
            ),

            'items': [
                {
                    'id': item.pk,
                    'medicine_name': item.medicine_name,
                    'dosage': item.dosage,
                    'duration': item.duration,
                    'quantity': item.quantity,
                    'instructions': item.instructions,
                }
                for item in items
            ],
        }

    # =====================================
    # CREATE
    # =====================================

    @transaction.atomic
    def create(self, validated_data):

        items_data = validated_data.pop('items')

        validated_data.pop('change_reason', None)

        request = self.context.get('request')

        if (
            request is None
            or not request.user.is_authenticated
        ):

            raise serializers.ValidationError(
                "Authenticated user is required."
            )

        if not request.user.pharmacy_id:

            raise serializers.ValidationError(
                "User must belong to a pharmacy."
            )

        # Ownership is always assigned by the server.
        # Client-supplied ownership values are ignored.
        prescription = Prescription.objects.create(
            pharmacy_id=request.user.pharmacy_id,
            created_by=request.user,
            **validated_data
        )

        PrescriptionItem.objects.bulk_create([
            PrescriptionItem(
                prescription=prescription,
                **item_data
            )
            for item_data in items_data
        ])

        return prescription

    # =====================================
    # UPDATE WITH AUDIT HISTORY
    # =====================================

    @transaction.atomic
    def update(self, instance, validated_data):

        request = self.context.get('request')

        if (
            request is None
            or not request.user.is_authenticated
        ):

            raise serializers.ValidationError(
                "Authenticated user is required."
            )

        if not request.user.pharmacy_id:

            raise serializers.ValidationError(
                "User must belong to a pharmacy."
            )

        # Defensive protection against image modification.
        if 'prescription_image' in validated_data:

            raise serializers.ValidationError({
                'prescription_image': (
                    "The original prescription image "
                    "cannot be replaced or removed."
                )
            })

        # Lock the prescription row and verify tenant ownership.
        try:

            instance = (
                Prescription.objects
                .select_for_update()
                .get(
                    pk=instance.pk,
                    pharmacy_id=request.user.pharmacy_id,
                )
            )

        except Prescription.DoesNotExist:

            raise serializers.ValidationError(
                "Prescription is not available in your pharmacy."
            )

        items_data = validated_data.pop(
            'items',
            None,
        )

        change_reason = validated_data.pop(
            'change_reason',
            '',
        )

        # Capture the complete old state before modification.
        before_data = self.get_prescription_snapshot(instance)

        # Preserve the original image reference.
        original_image_name = (
            instance.prescription_image.name
            if instance.prescription_image
            else None
        )

        # Update permitted prescription fields.
        for attr, value in validated_data.items():

            setattr(instance, attr, value)

        # Never replace the original image reference.
        if original_image_name:

            instance.prescription_image.name = original_image_name

        instance.save()

        # Replace nested items only when explicitly supplied.
        if items_data is not None:

            instance.items.all().delete()

            PrescriptionItem.objects.bulk_create([
                PrescriptionItem(
                    prescription=instance,
                    **item_data
                )
                for item_data in items_data
            ])

        # Capture the complete updated state.
        after_data = self.get_prescription_snapshot(instance)

        # Parent row lock serializes updates to this prescription.
        last_revision = (
            PrescriptionRevision.objects
            .filter(prescription=instance)
            .order_by('-revision_number')
            .values_list('revision_number', flat=True)
            .first()
        )

        next_revision_number = (
            last_revision + 1
            if last_revision is not None
            else 1
        )

        # Create an audit revision only when actual data changes.
        if before_data != after_data:

            PrescriptionRevision.objects.create(
                prescription=instance,
                revision_number=next_revision_number,
                changed_by=request.user,
                change_reason=change_reason,
                before_data=before_data,
                after_data=after_data,
            )

        return instance
