"""
Product model.

Tags are stored as a JSONField (Python list) for efficient querying
and cleaner data handling compared to comma-separated strings.
"""
from django.db import models


class Product(models.Model):
    """A product in the Rivyou catalog."""

    product_name = models.CharField(
        max_length=255,
        db_index=True,
        help_text="Name of the product.",
    )
    product_description = models.TextField(
        help_text="Detailed description of the product.",
    )
    category = models.CharField(
        max_length=100,
        db_index=True,
        help_text="Product category (e.g., Smartphones, Chargers, Back Covers).",
    )
    tags = models.JSONField(
        default=list,
        help_text="List of tags associated with the product.",
    )

    class Meta:
        ordering = ['id']
        indexes = [
            models.Index(fields=['category'], name='idx_product_category'),
            models.Index(fields=['product_name'], name='idx_product_name'),
            models.Index(fields=['tags'], name='idx_product_tags'),
        ]

    def __str__(self):
        return f"[{self.id}] {self.product_name} ({self.category})"
