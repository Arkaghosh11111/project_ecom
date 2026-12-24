from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('shop', '0010_category_product_category'),
    ]

    operations = [
        migrations.CreateModel(
            name='ProductSizePrice',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('size', models.CharField(max_length=32)),
                ('price', models.DecimalField(decimal_places=2, max_digits=10)),
                ('product', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='size_price_rows', to='shop.product')),
            ],
            options={
                'db_table': 'product_size_prices',
                'ordering': ['size'],
            },
        ),
        migrations.AddConstraint(
            model_name='productsizeprice',
            constraint=models.UniqueConstraint(fields=('product', 'size'), name='unique_product_size_price'),
        ),
    ]
