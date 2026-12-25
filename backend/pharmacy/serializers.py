
from rest_framework import serializers

from .models import Pharmacy, PharmacyAuditLog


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


class PharmacyAuditLogSerializer(serializers.ModelSerializer):

    pharmacy_name = serializers.CharField(
        source='pharmacy.name',
        read_only=True
    )

    actor_username = serializers.CharField(
        source='actor.username',
        read_only=True,
        allow_null=True
    )

    class Meta:
        model = PharmacyAuditLog

        fields = [
            'id',
            'pharmacy',
            'pharmacy_name',
            'actor',
            'actor_username',
            'action',
            'old_status',
            'new_status',
            'created_at',
        ]

        read_only_fields = fields
