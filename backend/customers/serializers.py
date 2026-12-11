
from rest_framework import serializers
from .models import Customer


class CustomerSerializer(serializers.ModelSerializer):

    class Meta:
        model = Customer

        fields = '__all__'

        read_only_fields = (
            'pharmacy',
            'is_active',
            'created_at',
            'updated_at',
        )

    def validate_phone(self, value):

        request = self.context.get('request')

        if not request or not request.user.is_authenticated:
            raise serializers.ValidationError(
                "Authenticated user is required."
            )

        pharmacy_id = request.user.pharmacy_id

        if not pharmacy_id:
            raise serializers.ValidationError(
                "User is not associated with a pharmacy."
            )

        customers = Customer.objects.filter(
            pharmacy_id=pharmacy_id,
            phone=value
        )

        if self.instance:
            customers = customers.exclude(
                pk=self.instance.pk
            )

        if customers.exists():
            raise serializers.ValidationError(
                "A customer with this phone number already exists in your pharmacy."
            )

        return value
