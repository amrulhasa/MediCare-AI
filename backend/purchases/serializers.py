
from django.db import transaction
from rest_framework import serializers

from .models import Purchase, PurchaseItem
from medicines.models import Medicine


class PurchaseItemSerializer(serializers.ModelSerializer):

    medicine = serializers.PrimaryKeyRelatedField(
        queryset=Medicine.objects.none()
    )

    class Meta:
        model = PurchaseItem

        fields = (
            'id',
            'medicine',
            'batch_number',
            'manufacturing_date',
            'expiry_date',
            'quantity',
            'purchase_price',
            'selling_price',
            'subtotal',
        )

        read_only_fields = (
            'id',
            'subtotal',
        )

    def get_fields(self):

        fields = super().get_fields()
        request = self.context.get('request')

        if request and request.user.is_authenticated:
            fields['medicine'].queryset = Medicine.objects.filter(
                pharmacy_id=request.user.pharmacy_id,
                is_active=True,
            )

        return fields

    def validate(self, attrs):

        medicine = attrs.get('medicine')
        quantity = attrs.get('quantity')
        manufacturing_date = attrs.get('manufacturing_date')
        expiry_date = attrs.get('expiry_date')
        purchase_price = attrs.get('purchase_price')
        selling_price = attrs.get('selling_price')

        # Archived medicine protection
        if medicine and not medicine.is_active:
            raise serializers.ValidationError({
                'medicine': 'Cannot purchase an archived medicine.'
            })

        # Quantity validation
        if quantity is not None and quantity <= 0:
            raise serializers.ValidationError({
                'quantity': 'Quantity must be greater than zero.'
            })

        # Expiry date validation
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

        # Purchase price validation
        if purchase_price is not None and purchase_price < 0:
            raise serializers.ValidationError({
                'purchase_price': 'Purchase price cannot be negative.'
            })

        # Selling price validation
        if selling_price is not None and selling_price < 0:
            raise serializers.ValidationError({
                'selling_price': 'Selling price cannot be negative.'
            })

        # Selling price must not be lower than purchase price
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

        return attrs


class PurchaseSerializer(serializers.ModelSerializer):

    items = PurchaseItemSerializer(many=True)

    class Meta:
        model = Purchase

        fields = (
            'id',
            'supplier',
            'invoice_number',
            'total_amount',
            'status',
            'purchase_date',
            'created_at',
            'items',
        )

        read_only_fields = (
            'id',
            'total_amount',
            'status',
            'created_at',
        )

    def validate_supplier(self, value):

        request = self.context.get('request')

        if request and request.user.is_authenticated:

            if (
                not request.user.pharmacy_id
                or value.pharmacy_id != request.user.pharmacy_id
            ):
                raise serializers.ValidationError(
                    'This supplier does not belong to your pharmacy.'
                )

        return value

    def validate_invoice_number(self, value):

        request = self.context.get('request')

        if request and request.user.is_authenticated:

            queryset = Purchase.objects.filter(
                pharmacy_id=request.user.pharmacy_id,
                invoice_number=value,
            )

            if self.instance:
                queryset = queryset.exclude(
                    pk=self.instance.pk
                )

            if queryset.exists():
                raise serializers.ValidationError(
                    'An invoice with this number already exists '
                    'in your pharmacy.'
                )

        return value

    def validate_items(self, value):

        if not value:
            raise serializers.ValidationError(
                'At least one medicine item is required.'
            )

        if self.instance and self.instance.status != 'pending':
            raise serializers.ValidationError(
                'Only pending purchases can be updated.'
            )

        # Validate duplicate medicine batch details
        batch_details = {}

        for item in value:

            medicine = item['medicine']

            if not medicine.is_active:
                raise serializers.ValidationError(
                    f'Cannot purchase archived medicine: {medicine.name}.'
                )

            key = (
                medicine.id,
                item['batch_number'],
            )

            details = (
                item['manufacturing_date'],
                item['expiry_date'],
                item['purchase_price'],
                item['selling_price'],
            )

            if key in batch_details and batch_details[key] != details:
                raise serializers.ValidationError(
                    f'Inconsistent details for batch: '
                    f'{item["batch_number"]}'
                )

            batch_details[key] = details

        return value

    def validate(self, attrs):

        if self.instance:

            if self.instance.status != 'pending':
                raise serializers.ValidationError(
                    'Only pending purchases can be updated.'
                )

            if 'items' in attrs:
                raise serializers.ValidationError(
                    'Purchase items cannot be updated after creation.'
                )

        return attrs

    @transaction.atomic
    def create(self, validated_data):

        items_data = validated_data.pop('items')
        request = self.context['request']
        pharmacy = request.user.pharmacy

        # Lock medicines in deterministic order and re-check status.
        medicine_ids = sorted({
            item['medicine'].id
            for item in items_data
        })

        locked_medicines = {
            medicine.id: medicine
            for medicine in (
                Medicine.objects
                .select_for_update()
                .filter(
                    id__in=medicine_ids,
                    pharmacy=pharmacy,
                    is_active=True,
                )
                .order_by('id')
            )
        }

        if len(locked_medicines) != len(medicine_ids):
            raise serializers.ValidationError(
                'One or more medicines are unavailable, '
                'archived, or do not belong to your pharmacy.'
            )

        purchase = Purchase.objects.create(
            pharmacy=pharmacy,
            purchased_by=request.user,
            **validated_data
        )

        total_amount = 0

        for item_data in items_data:

            medicine_id = item_data['medicine'].id

            # Use the freshly locked medicine instance.
            item_data['medicine'] = locked_medicines[medicine_id]

            quantity = item_data['quantity']
            purchase_price = item_data['purchase_price']

            subtotal = quantity * purchase_price
            total_amount += subtotal

            PurchaseItem.objects.create(
                purchase=purchase,
                subtotal=subtotal,
                **item_data
            )

        purchase.total_amount = total_amount

        purchase.save(
            update_fields=['total_amount']
        )

        return purchase
