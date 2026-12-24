from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('shop', '0008_order_shipping_address_line1_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='product',
            name='size_prices',
            field=models.JSONField(
                blank=True,
                default=dict,
                help_text='Per-size prices, for example: {"XS": "499.00", "XL": "599.00"}',
            ),
        ),
    ]
