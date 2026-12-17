"""Serializers for the Glow Beauty REST API."""

from rest_framework import serializers

from .models import Product, Review, Store


class StoreSerializer(serializers.ModelSerializer):
    """Serialises store information and validates new store data."""

    class Meta:
        """Defines the fields included in the store serializer."""

        model = Store
        fields = ["id", "vendor", "name", "description"]
        read_only_fields = ["id", "vendor"]


class ProductSerializer(serializers.ModelSerializer):
    """Serialises product information and validates product data."""

    class Meta:
        """Defines the fields included in the product serializer."""

        model = Product
        fields = [
            "id",
            "store",
            "name",
            "description",
            "price",
            "stock",
        ]
        read_only_fields = ["id", "store"]


class ReviewSerializer(serializers.ModelSerializer):
    """Serialises product reviews for vendors to retrieve."""

    class Meta:
        """Defines the fields included in the review serializer."""

        model = Review
        fields = [
            "id",
            "buyer",
            "product",
            "rating",
            "comment",
            "verified",
            "date_created",
        ]
        read_only_fields = fields
