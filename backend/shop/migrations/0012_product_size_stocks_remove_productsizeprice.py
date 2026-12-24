from django.db import migrations, models


def copy_size_prices(apps, schema_editor):
    Product = apps.get_model("shop", "Product")
    ProductSizePrice = apps.get_model("shop", "ProductSizePrice")
    database = schema_editor.connection.alias

    for product in Product.objects.using(database).all():
        prices = product.size_prices if isinstance(product.size_prices, dict) else {}
        for size_price in ProductSizePrice.objects.using(database).filter(product_id=product.pk):
            prices[size_price.size] = str(size_price.price)
        product.size_prices = prices
        product.save(using=database, update_fields=["size_prices"])


class Migration(migrations.Migration):

    dependencies = [
        ('shop', '0011_productsizeprice'),
    ]

    operations = [
        migrations.AddField(
            model_name='product',
            name='size_stocks',
            field=models.JSONField(
                blank=True,
                default=dict,
                help_text='Per-size stock quantities, for example: {"XS": 5, "XL": 2}',
            ),
        ),
        migrations.RunPython(copy_size_prices, migrations.RunPython.noop),
        migrations.DeleteModel(
            name='ProductSizePrice',
        ),
    ]
