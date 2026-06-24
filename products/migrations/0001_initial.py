from django.db import migrations, models

class Migration(migrations.Migration):
    initial = True

    dependencies = [
    ]

    operations = [
        migrations.CreateModel(
            name='Product',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('product_name', models.CharField(db_index=True, help_text='Name of the product.', max_length=255)),
                ('product_description', models.TextField(help_text='Detailed description of the product.')),
                ('category', models.CharField(db_index=True, help_text='Product category (e.g., Smartphones, Chargers, Back Covers).', max_length=100)),
                ('tags', models.JSONField(default=list, help_text='List of tags associated with the product.')),
            ],
            options={
                'ordering': ['id'],
                'indexes': [models.Index(fields=['category'], name='idx_product_category'), models.Index(fields=['product_name'], name='idx_product_name')],
            },
        ),
    ]
