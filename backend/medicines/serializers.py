
from rest_framework import serializers
from .models import Medicine, MedicineBatch


class MedicineSerializer(serializers.ModelSerializer):

    class Meta:
        model = Medicine
        fields = '__all__'

        read_only_fields = (
            'id',
            'pharmacy',
            'created_at',
            'updated_at',
        )

    def validate_unit_price(self, value):
        if value < 0:
            raise serializers.ValidationError(
                "Medicine price cannot be negative."
            )

        return value

    def validate_reorder_level(self, value):
        if value < 0:
            raise serializers.ValidationError(
                "Reorder level cannot be negative."
            )

        return value


class MedicineBatchSerializer(serializers.ModelSerializer):

    class Meta:
        model = MedicineBatch
        fields = '__all__'

        read_only_fields = (
            'id',
            'created_at',
            'updated_at',
        )

    def validate_medicine(self, value):

        request = self.context.get('request')

        if request:
            user = request.user

            if not user.is_authenticated or not user.pharmacy_id:
                raise serializers.ValidationError(
                    "You must belong to a pharmacy."
                )

            if value.pharmacy_id != user.pharmacy_id:
                raise serializers.ValidationError(
                    "You can only create batches for medicines in your pharmacy."
                )

            if not value.is_active:
                raise serializers.ValidationError(
                    "Cannot create or assign a batch to an archived medicine."
                )

        # Existing batch cannot be reassigned to another medicine.
        if (
            self.instance
            and value.pk != self.instance.medicine_id
        ):
            raise serializers.ValidationError(
                "An existing batch cannot be reassigned to another medicine."
            )

        return value

    def validate_quantity(self, value):

        if value < 0:
            raise serializers.ValidationError(
                "Quantity cannot be negative."
            )

        return value

    def validate_purchase_price(self, value):

        if value < 0:
            raise serializers.ValidationError(
                "Purchase price cannot be negative."
            )

        return value

    def validate_selling_price(self, value):

        if value < 0:
            raise serializers.ValidationError(
                "Selling price cannot be negative."
            )

        return value

    def validate(self, attrs):

        manufacturing_date = attrs.get(
            'manufacturing_date',
            getattr(self.instance, 'manufacturing_date', None)
        )

        expiry_date = attrs.get(
            'expiry_date',
            getattr(self.instance, 'expiry_date', None)
        )

        purchase_price = attrs.get(
            'purchase_price',
            getattr(self.instance, 'purchase_price', None)
        )

        selling_price = attrs.get(
            'selling_price',
            getattr(self.instance, 'selling_price', None)
        )

        # Date validation
        if (
            manufacturing_date
            and expiry_date
            and expiry_date <= manufacturing_date
        ):
            raise serializers.ValidationError({
                'expiry_date': (
                    'Expiry date must be after manufacturing date.'
                )
            })

        # Selling price must not be lower than purchase price.
        if (
            purchase_price is not None
            and selling_price is not None
            and selling_price < purchase_price
        ):
            raise serializers.ValidationError({
                'selling_price': (
                    'Selling price cannot be lower than purchase price.'
                )
            })

        # Check the effective medicine and active status.
        medicine = attrs.get(
            'medicine',
            self.instance.medicine if self.instance else None
        )

        is_active = attrs.get(
            'is_active',
            self.instance.is_active if self.instance else True
        )

        if medicine and is_active and not medicine.is_active:
            raise serializers.ValidationError({
                'is_active': (
                    'Cannot activate a batch under an archived medicine.'
                )
            })

        return attrs
