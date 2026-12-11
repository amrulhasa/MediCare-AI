
from rest_framework import serializers
from .models import Pharmacy


class PharmacySerializer(serializers.ModelSerializer):

    class Meta:
        model = Pharmacy

        fields = [
            'id',
            'name',
            'owner_name',
            'email',
            'phone',
            'address',
            'registration_date',
            'status',
            'is_verified',
            'is_active',
        ]

        read_only_fields = [
            'id',
            'registration_date',
            'status',
            'is_verified',
            'is_active',
        ]
