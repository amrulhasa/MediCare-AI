
from rest_framework import serializers
from .models import Supplier


class SupplierSerializer(serializers.ModelSerializer):

    class Meta:
        model = Supplier
        fields = '__all__'

        read_only_fields = (
            'id',
            'pharmacy',
            'created_at',
            'updated_at',
        )

    def validate_phone(self, value):

        request = self.context.get('request')

        if not request or not request.user.is_authenticated:
            raise serializers.ValidationError(
                "Authentication is required."
            )

        user = request.user

        if not user.pharmacy_id:
            raise serializers.ValidationError(
                "You must belong to a pharmacy."
            )

        suppliers = Supplier.objects.filter(
            pharmacy_id=user.pharmacy_id,
            phone=value
        )

        if self.instance:
            suppliers = suppliers.exclude(pk=self.instance.pk)

        if suppliers.exists():
            raise serializers.ValidationError(
                "A supplier with this phone number already exists in your pharmacy."
            )

        return value
