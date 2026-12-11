
from django.db import migrations, models


def populate_saleitem_purchase_price(apps, schema_editor):
    SaleItem = apps.get_model('sales', 'SaleItem')

    for item in SaleItem.objects.filter(
        purchase_price__isnull=True
    ).iterator():

        item.purchase_price = item.batch.purchase_price
        item.save(update_fields=['purchase_price'])


class Migration(migrations.Migration):

    dependencies = [
        (
            'medicines',
            '0004_medicine_is_active_medicinebatch_is_active_and_more'
        ),
        (
            'sales',
            '0002_sale_sale_total_amount_non_negative_and_more'
        ),
    ]

    operations = [
        migrations.AddField(
            model_name='saleitem',
            name='purchase_price',
            field=models.DecimalField(
                blank=True,
                decimal_places=2,
                max_digits=10,
                null=True
            ),
        ),

        migrations.RunPython(
            populate_saleitem_purchase_price,
            migrations.RunPython.noop
        ),

        migrations.AddConstraint(
            model_name='saleitem',
            constraint=models.CheckConstraint(
                condition=(
                    models.Q(purchase_price__isnull=True)
                    | models.Q(purchase_price__gte=0)
                ),
                name='sale_item_purchase_price_non_negative'
            ),
        ),
    ]
