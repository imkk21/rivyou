"""
Product serializers.
"""
from rest_framework import serializers
from .models import Product


class ProductSerializer(serializers.ModelSerializer):
    """Standard serializer for Product CRUD operations."""

    class Meta:
        model = Product
        fields = ['id', 'product_name', 'product_description', 'category', 'tags']


class SearchResultSerializer(serializers.ModelSerializer):
    """
    Extended serializer for search results.
    Adds relevance_score and rank_reason fields.
    """
    relevance_score = serializers.FloatField(read_only=True)
    rank_reason = serializers.CharField(read_only=True)

    class Meta:
        model = Product
        fields = [
            'id', 'product_name', 'product_description',
            'category', 'tags', 'relevance_score', 'rank_reason',
        ]


class ProductCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating a new product."""

    class Meta:
        model = Product
        fields = ['product_name', 'product_description', 'category', 'tags']

    def validate_category(self, value):
        valid_categories = ['Smartphones', 'Chargers', 'Back Covers']
        if value not in valid_categories:
            raise serializers.ValidationError(
                f"Category must be one of: {', '.join(valid_categories)}"
            )
        return value

    def validate_tags(self, value):
        if not isinstance(value, list):
            raise serializers.ValidationError("Tags must be a list of strings.")
        if not all(isinstance(tag, str) for tag in value):
            raise serializers.ValidationError("Each tag must be a string.")
        return value
