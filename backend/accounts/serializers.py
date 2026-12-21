
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction

from rest_framework import serializers

from pharmacy.models import Pharmacy


User = get_user_model()


class OwnerRegistrationSerializer(serializers.Serializer):

    # Owner information
    username = serializers.CharField(max_length=150)
    email = serializers.EmailField()

    password = serializers.CharField(
        write_only=True,
        min_length=8
    )

    confirm_password = serializers.CharField(
        write_only=True
    )

    owner_name = serializers.CharField(max_length=150)
    phone = serializers.CharField(max_length=20)

    # Pharmacy information
    pharmacy_name = serializers.CharField(max_length=200)
    pharmacy_email = serializers.EmailField()
    pharmacy_phone = serializers.CharField(max_length=20)
    pharmacy_address = serializers.CharField()

    def validate_username(self, value):

        if User.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError(
                "This username is already taken."
            )

        return value

    def validate_email(self, value):

        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError(
                "This email is already registered."
            )

        return value

    def validate_pharmacy_email(self, value):

        if Pharmacy.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError(
                "This pharmacy email is already registered."
            )

        return value

    def validate(self, attrs):

        if attrs['password'] != attrs['confirm_password']:
            raise serializers.ValidationError({
                'confirm_password': "Passwords do not match."
            })

        candidate_user = User(
            username=attrs['username'],
            email=attrs['email'],
            first_name=attrs['owner_name'],
        )

        try:
            validate_password(
                attrs['password'],
                user=candidate_user
            )

        except DjangoValidationError as error:
            raise serializers.ValidationError({
                'password': error.messages
            })

        return attrs

    @transaction.atomic
    def create(self, validated_data):

        validated_data.pop('confirm_password')

        password = validated_data.pop('password')

        username = validated_data.pop('username')
        email = validated_data.pop('email')
        owner_name = validated_data.pop('owner_name')
        phone = validated_data.pop('phone')

        pharmacy_name = validated_data.pop('pharmacy_name')
        pharmacy_email = validated_data.pop('pharmacy_email')
        pharmacy_phone = validated_data.pop('pharmacy_phone')
        pharmacy_address = validated_data.pop('pharmacy_address')

        pharmacy = Pharmacy.objects.create(
            name=pharmacy_name,
            owner_name=owner_name,
            email=pharmacy_email,
            phone=pharmacy_phone,
            address=pharmacy_address,
            status='pending',
            is_verified=False,
            is_active=True,
        )

        owner = User(
            username=username,
            email=email,
            first_name=owner_name,
            phone=phone,
            role='pharmacy_owner',
            pharmacy=pharmacy,
            is_active=True,
            is_staff=False,
            is_superuser=False,
            is_email_verified=False,
        )

        owner.set_password(password)
        owner.save()

        return owner


class StaffCreationSerializer(serializers.ModelSerializer):

    email = serializers.EmailField(
        required=True,
        allow_blank=False,
    )

    role = serializers.ChoiceField(
        choices=[
            ('manager', 'Manager'),
            ('pharmacist', 'Pharmacist'),
            ('cashier', 'Cashier'),
            ('inventory_manager', 'Inventory Manager'),
            ('accountant', 'Accountant'),
        ]
    )

    class Meta:

        model = User

        fields = [
            'id',
            'username',
            'email',
            'first_name',
            'last_name',
            'phone',
            'role',
        ]

        read_only_fields = ['id']

    def validate_username(self, value):

        if User.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError(
                "This username is already taken."
            )

        return value

    def validate_email(self, value):

        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError(
                "This email is already registered."
            )

        return value

    def create(self, validated_data):

        staff = User(
            **validated_data,
            pharmacy=self.context['request'].user.pharmacy,
            is_active=True,
            is_staff=False,
            is_superuser=False,
            is_email_verified=False,
        )

        staff.set_unusable_password()
        staff.save()

        return staff


# ---------------------------------
# STAFF MANAGEMENT SERIALIZER
# ---------------------------------

class StaffManagementSerializer(serializers.ModelSerializer):

    role = serializers.ChoiceField(
        choices=[
            ('manager', 'Manager'),
            ('pharmacist', 'Pharmacist'),
            ('cashier', 'Cashier'),
            ('inventory_manager', 'Inventory Manager'),
            ('accountant', 'Accountant'),
        ],
        required=False,
    )

    class Meta:
        model = User

        fields = [
            'id',
            'username',
            'email',
            'first_name',
            'last_name',
            'phone',
            'role',
            'is_active',
            'is_email_verified',
            'date_joined',
            'last_login',
        ]

        read_only_fields = [
            'id',
            'username',
            'email',
            'is_active',
            'is_email_verified',
            'date_joined',
            'last_login',
        ]