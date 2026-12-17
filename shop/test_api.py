"""Tests for the Glow Beauty REST API."""

import base64

from django.contrib.auth.models import Group, User
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient

from .models import Product, Review, Store


class APITests(TestCase):
    """Tests API functionality, authentication and permissions."""

    def setUp(self):
        """Create users, assign groups and prepare test data."""

        self.client = APIClient()

        self.vendor = User.objects.create_user(
            username="testvendor",
            password="TestPassword123",
        )

        self.other_vendor = User.objects.create_user(
            username="othervendor",
            password="TestPassword123",
        )

        self.buyer = User.objects.create_user(
            username="testbuyer",
            password="TestPassword123",
        )

        # Retrieve the groups created by signals.py.
        vendors = Group.objects.get(name="Vendors")
        buyers = Group.objects.get(name="Buyers")

        self.vendor.groups.add(vendors)
        self.other_vendor.groups.add(vendors)
        self.buyer.groups.add(buyers)

        self.store = Store.objects.create(
            vendor=self.vendor,
            name="Glow Cosmetics",
            description="A beauty store.",
        )

        self.product = Product.objects.create(
            store=self.store,
            name="Lip Gloss",
            description="A moisturising lip gloss.",
            price="89.99",
            stock=20,
        )

    def authenticate(self, user):
        """Authenticate a user using Basic Authentication."""

        credentials = f"{user.username}:TestPassword123"
        encoded = base64.b64encode(credentials.encode()).decode()

        self.client.credentials(HTTP_AUTHORIZATION=f"Basic {encoded}")

    def test_vendor_create_store(self):
        """Check that a vendor can create a store."""

        self.authenticate(self.vendor)

        response = self.client.post(
            reverse("api_create_store"),
            {
                "name": "Beauty Essentials",
                "description": "Makeup and skincare products.",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)

        self.assertTrue(
            Store.objects.filter(
                name="Beauty Essentials",
                vendor=self.vendor,
            ).exists()
        )

    def test_vendor_retrieve_stores(self):
        """Check that a vendor can retrieve stores."""

        self.authenticate(self.vendor)

        response = self.client.get(
            reverse(
                "api_vendor_stores",
                args=[self.vendor.id],
            )
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data[0]["name"], self.store.name)

    def test_vendor_add_product(self):
        """Check that a vendor can add a product."""

        self.authenticate(self.vendor)

        response = self.client.post(
            reverse(
                "api_store_products",
                args=[self.store.id],
            ),
            {
                "name": "Mascara",
                "description": "Volumising mascara.",
                "price": "120.00",
                "stock": 10,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)

        self.assertTrue(
            Product.objects.filter(
                name="Mascara",
                store=self.store,
            ).exists()
        )

    def test_vendor_retrieve_products(self):
        """Check that a vendor can retrieve store products."""

        self.authenticate(self.vendor)

        response = self.client.get(
            reverse(
                "api_store_products",
                args=[self.store.id],
            )
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data[0]["name"],
            self.product.name,
        )

    def test_vendor_retrieve_reviews(self):
        """Check that a vendor can retrieve product reviews."""

        Review.objects.create(
            buyer=self.buyer,
            product=self.product,
            rating=5,
            comment="Lovely lip gloss.",
            verified=False,
        )

        self.authenticate(self.vendor)

        response = self.client.get(
            reverse(
                "api_product_reviews",
                args=[self.product.id],
            )
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data[0]["rating"], 5)

    def test_buyer_retrieve_stores(self):
        """Check that a buyer can retrieve vendor stores."""

        self.authenticate(self.buyer)

        response = self.client.get(
            reverse(
                "api_vendor_stores",
                args=[self.vendor.id],
            )
        )

        self.assertEqual(response.status_code, 200)

    def test_buyer_retrieve_products(self):
        """Check that a buyer can retrieve store products."""

        self.authenticate(self.buyer)

        response = self.client.get(
            reverse(
                "api_store_products",
                args=[self.store.id],
            )
        )

        self.assertEqual(response.status_code, 200)

    def test_buyer_cannot_create_store(self):
        """Check that buyers cannot create stores."""

        self.authenticate(self.buyer)

        response = self.client.post(
            reverse("api_create_store"),
            {
                "name": "New Store",
                "description": "A test store.",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 403)

    def test_vendor_cannot_add_product_to_other_store(self):
        """Prevent vendors from adding products to other stores."""

        self.authenticate(self.other_vendor)

        response = self.client.post(
            reverse(
                "api_store_products",
                args=[self.store.id],
            ),
            {
                "name": "Mascara",
                "description": "A beauty product.",
                "price": "120.00",
                "stock": 10,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 403)

    def test_unauthenticated_access(self):
        """Check that unauthenticated API access is denied."""

        response = self.client.get(
            reverse(
                "api_vendor_stores",
                args=[self.vendor.id],
            )
        )

        self.assertEqual(response.status_code, 401)

    def test_invalid_product_data(self):
        """Check that invalid product information is rejected."""

        self.authenticate(self.vendor)

        response = self.client.post(
            reverse(
                "api_store_products",
                args=[self.store.id],
            ),
            {
                "name": "Mascara",
                "description": "A beauty product.",
                "price": "-10.00",
                "stock": -5,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_xml_response(self):
        """Check that the API supports XML responses."""

        self.authenticate(self.vendor)

        response = self.client.get(
            reverse(
                "api_vendor_stores",
                args=[self.vendor.id],
            ),
            HTTP_ACCEPT="application/xml",
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn(
            "application/xml",
            response["Content-Type"],
        )
