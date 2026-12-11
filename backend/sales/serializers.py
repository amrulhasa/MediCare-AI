
from collections import defaultdict

from django.db import transaction, IntegrityError
from django.utils import timezone

from rest_framework import serializers

from .models import Sale, SaleItem
from medicines.models import Medicine, MedicineBatch


class SaleItemSerializer(serializers.ModelSerializer):

    class Meta:
        model = SaleItem

        fields = (
            'id',
            'medicine',
            'batch',
            'quantity',
            'unit_price',
            'purchase_price',
            'subtotal',
        )

        read_only_fields = (
            'id',
            'unit_price',
            'purchase_price',
            'subtotal',
        )

    def validate(self, attrs):

        medicine = attrs['medicine']
        batch = attrs['batch']
        quantity = attrs['quantity']

        request = self.context.get('request')

        if batch.medicine_id != medicine.id:
            raise serializers.ValidationError(
                "Selected batch does not belong to this medicine."
            )

        if request:
            if medicine.pharmacy_id != request.user.pharmacy_id:
                raise serializers.ValidationError(
                    "This medicine does not belong to your pharmacy."
                )

        if not medicine.is_active:
            raise serializers.ValidationError(
                "Cannot sell an archived medicine."
            )

        if not batch.is_active:
            raise serializers.ValidationError(
                "Cannot sell from an archived batch."
            )

        if quantity <= 0:
            raise serializers.ValidationError(
                "Quantity must be greater than zero."
            )

        if batch.expiry_date < timezone.localdate():
            raise serializers.ValidationError(
                "Cannot sell expired medicine."
            )

        return attrs


class SaleSerializer(serializers.ModelSerializer):

    items = SaleItemSerializer(many=True)

    class Meta:
        model = Sale

        fields = (
            'id',
            'invoice_number',
            'customer_name',
            'customer_phone',
            'payment_method',
            'total_amount',
            'created_at',
            'items',
        )

        read_only_fields = (
            'id',
            'total_amount',
            'created_at',
        )

    def validate_invoice_number(self, value):

        request = self.context.get('request')

        if request and request.user.is_authenticated:

            pharmacy = request.user.pharmacy

            if pharmacy is None:
                raise serializers.ValidationError(
                    "Your account is not linked to a pharmacy."
                )

            sales = Sale.objects.filter(
                pharmacy=pharmacy,
                invoice_number=value,
            )

            if self.instance:
                sales = sales.exclude(
                    id=self.instance.id
                )

            if sales.exists():
                raise serializers.ValidationError(
                    "This invoice number already exists."
                )

        return value

    def validate_items(self, value):

        if not value:
            raise serializers.ValidationError(
                "At least one medicine item is required."
            )

        return value

    def create(self, validated_data):

        items_data = validated_data.pop('items')
        request = self.context['request']
        pharmacy = request.user.pharmacy

        if pharmacy is None:
            raise serializers.ValidationError(
                "Your account is not linked to a pharmacy."
            )

        try:

            with transaction.atomic():

                # Collect unique medicine and batch IDs.
                medicine_ids = sorted({
                    item['medicine'].id
                    for item in items_data
                })

                batch_ids = sorted({
                    item['batch'].id
                    for item in items_data
                })

                # Aggregate quantities by batch.
                required_quantity_by_batch = defaultdict(int)

                for item in items_data:
                    required_quantity_by_batch[
                        item['batch'].id
                    ] += item['quantity']

                # Lock medicines in consistent ID order.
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
                        "One or more medicines are unavailable or archived."
                    )

                # Lock batches in consistent ID order.
                locked_batches = {
                    batch.id: batch
                    for batch in (
                        MedicineBatch.objects
                        .select_for_update()
                        .filter(
                            id__in=batch_ids,
                            medicine__pharmacy=pharmacy,
                            is_active=True,
                        )
                        .order_by('id')
                    )
                }

                if len(locked_batches) != len(batch_ids):
                    raise serializers.ValidationError(
                        "One or more batches are unavailable or archived."
                    )

                today = timezone.localdate()

                # Validate all batches before creating the sale.
                for batch_id, required_quantity in (
                    required_quantity_by_batch.items()
                ):

                    batch = locked_batches[batch_id]

                    if batch.medicine_id not in locked_medicines:
                        raise serializers.ValidationError(
                            "Batch medicine is unavailable."
                        )

                    if batch.expiry_date < today:
                        raise serializers.ValidationError(
                            "Cannot sell expired medicine."
                        )

                    if batch.quantity < required_quantity:
                        raise serializers.ValidationError(
                            f"Insufficient stock for "
                            f"{locked_medicines[batch.medicine_id].name}."
                        )

                # Create sale after stock validation.
                sale = Sale.objects.create(
                    pharmacy=pharmacy,
                    sold_by=request.user,
                    total_amount=0,
                    **validated_data
                )

                total_amount = 0

                for item_data in items_data:

                    medicine_id = item_data['medicine'].id
                    batch_id = item_data['batch'].id
                    quantity = item_data['quantity']

                    locked_medicine = locked_medicines[medicine_id]
                    locked_batch = locked_batches[batch_id]

                    if locked_batch.medicine_id != locked_medicine.id:
                        raise serializers.ValidationError(
                            "Selected batch does not belong to this medicine."
                        )

                    unit_price = locked_batch.selling_price
                    purchase_price = locked_batch.purchase_price
                    subtotal = unit_price * quantity

                    # Deduct stock.
                    locked_batch.quantity -= quantity

                    locked_batch.save(
                        update_fields=['quantity']
                    )

                    # Save sale-time selling and purchase price snapshots.
                    SaleItem.objects.create(
                        sale=sale,
                        medicine=locked_medicine,
                        batch=locked_batch,
                        quantity=quantity,
                        unit_price=unit_price,
                        purchase_price=purchase_price,
                        subtotal=subtotal,
                    )

                    total_amount += subtotal

                sale.total_amount = total_amount

                sale.save(
                    update_fields=['total_amount']
                )

                return sale

        except IntegrityError:

            # The transaction has rolled back before this query.
            if Sale.objects.filter(
                pharmacy=pharmacy,
                invoice_number=validated_data['invoice_number'],
            ).exists():

                raise serializers.ValidationError({
                    'invoice_number': (
                        'This invoice number already exists.'
                    )
                })

            raise
