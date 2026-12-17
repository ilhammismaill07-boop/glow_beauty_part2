"""Database models for the Glow Beauty application."""

from decimal import Decimal

from django.contrib.auth.models import User
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone


class Store(models.Model):
    """Represents a store owned by a vendor."""

    vendor = models.ForeignKey(User, on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    description = models.TextField()

    def __str__(self):
        """Return the store name."""
        return self.name


class Product(models.Model):
    """Represents a product belonging to a store."""

    store = models.ForeignKey(Store, on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    description = models.TextField()
    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    stock = models.PositiveIntegerField(default=0)

    def __str__(self):
        """Return the product name."""
        return self.name


class Purchase(models.Model):
    """Stores information about a buyer's completed purchase."""

    buyer = models.ForeignKey(User, on_delete=models.CASCADE)
    product = models.ForeignKey(
        Product,
        on_delete=models.SET_NULL,
        null=True,
    )
    product_name = models.CharField(max_length=100)
    quantity = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    price = models.DecimalField(max_digits=10, decimal_places=2)
    purchase_date = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        """Return the buyer's username and purchased product."""
        return f"{self.buyer.username} - {self.product_name}"


class Review(models.Model):
    """Stores product ratings and comments submitted by buyers."""

    buyer = models.ForeignKey(User, on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    rating = models.PositiveIntegerField(
        validators=[
            MinValueValidator(1),
            MaxValueValidator(5),
        ]
    )
    comment = models.TextField()
    verified = models.BooleanField(default=False)
    date_created = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        """Return the reviewer's username and product name."""
        return f"{self.buyer.username} - {self.product.name}"


class ResetToken(models.Model):
    """Stores password reset tokens and their expiry dates."""

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    token = models.CharField(max_length=64, unique=True)
    expiry = models.DateTimeField()
    used = models.BooleanField(default=False)

    def is_valid(self):
        """Check whether the token is unused and has not expired."""
        return not self.used and timezone.now() < self.expiry

    def __str__(self):
        """Return the username associated with the reset token."""
        return self.user.username
