"""
Django management command to load products from CSV into the database.

Usage:
    python manage.py load_products
    python manage.py load_products --file path/to/custom.csv
    python manage.py load_products --clear  (clears existing data first)
"""
import csv
import os
from django.core.management.base import BaseCommand, CommandError
from django.conf import settings
from products.models import Product


class Command(BaseCommand):
    help = 'Load products from products_data.csv into the database.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--file',
            type=str,
            default=os.path.join(settings.BASE_DIR, 'products_data.csv'),
            help='Path to the CSV file (default: products_data.csv in project root).',
        )
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Clear all existing products before loading.',
        )

    def handle(self, *args, **options):
        csv_path = options['file']

        if not os.path.exists(csv_path):
            raise CommandError(f'CSV file not found: {csv_path}')

        # Optionally clear existing data
        if options['clear']:
            count = Product.objects.count()
            Product.objects.all().delete()
            self.stdout.write(self.style.WARNING(f'Cleared {count} existing products.'))

        self.stdout.write(f'Loading products from: {csv_path}')

        products_to_create = []
        skipped = 0

        with open(csv_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)

            for row_num, row in enumerate(reader, start=2):
                try:
                    # Parse tags: split comma-separated string into a list
                    raw_tags = row.get('tags', '')
                    tags = [tag.strip() for tag in raw_tags.split(',') if tag.strip()]

                    product = Product(
                        id=int(row['id']),
                        product_name=row['product_name'].strip(),
                        product_description=row['product_description'].strip(),
                        category=row['category'].strip(),
                        tags=tags,
                    )
                    products_to_create.append(product)

                except (ValueError, KeyError) as e:
                    skipped += 1
                    self.stderr.write(
                        self.style.ERROR(f'Row {row_num}: Skipped due to error: {e}')
                    )

        # Bulk create for performance
        if products_to_create:
            Product.objects.bulk_create(
                products_to_create,
                ignore_conflicts=True,  # Skip duplicates if re-running
            )

        loaded = len(products_to_create)
        self.stdout.write(self.style.SUCCESS(
            f'Successfully loaded {loaded} products. '
            f'({skipped} skipped due to errors.)'
        ))

        # Show summary
        from django.db.models import Count
        categories = Product.objects.values('category').annotate(
            count=Count('id')
        ).order_by('category')

        self.stdout.write('\nCategory breakdown:')
        for cat in categories:
            self.stdout.write(f"  {cat['category']}: {cat['count']}")
