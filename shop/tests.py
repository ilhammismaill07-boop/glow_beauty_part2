from datetime import datetime, timezone
from decimal import Decimal

from django.contrib.auth.models import Group, Permission, User
from django.core import mail
from django.test import TestCase
from django.urls import reverse

from .models import Store, Product, Purchase, Review, ResetToken


class ShopTests(TestCase):

    def setUp(self):
        # Creates test accounts.
        self.vendor = User.objects.create_user(
            username="testvendor", password="VendorTest123!"
        )

        self.buyer = User.objects.create_user(
            username="testbuyer",
            email="buyer@example.com",
            password="BuyerTest123!",
        )

        # Assigns buyer permissions.
        group, created = Group.objects.get_or_create(name="Buyers")

        permissions = Permission.objects.filter(
            content_type__app_label="shop",
            codename__in=["add_purchase", "add_review"],
        )

        group.permissions.set(permissions)
        self.buyer.groups.add(group)

        # Creates a test store.
        self.store = Store.objects.create(
            vendor=self.vendor,
            name="Test Beauty Store",
            description="A skincare store.",
        )

        # Creates a test product.
        self.product = Product.objects.create(
            store=self.store,
            name="Facial Cleanser",
            description="Gentle facial cleanser.",
            price=Decimal("190.00"),
            stock=10,
        )

    def test_duplicate_review(self):
        """Check that a buyer cannot review a product twice a day."""

        self.client.force_login(self.buyer)

        url = reverse(
            "product_detail",
            args=[self.product.id],
        )

        review_data = {
            "rating": 5,
            "comment": "Lovely product.",
        }

        self.client.post(url, review_data)
        self.client.post(url, review_data)

        self.assertEqual(
            Review.objects.filter(
                buyer=self.buyer,
                product=self.product,
            ).count(),
            1,
        )

    def test_vendor_group_permissions(self):
        """Check that vendors have store and product permissions."""

        group = Group.objects.get(name="Vendors")

        self.assertTrue(
            group.permissions.filter(
                content_type__app_label="shop",
                codename="add_store",
            ).exists()
        )

        self.assertTrue(
            group.permissions.filter(
                content_type__app_label="shop",
                codename="add_product",
            ).exists()
        )

    def test_buyer_group_permissions(self):
        """Check that buyers cannot create stores."""

        group = Group.objects.get(name="Buyers")

        self.assertFalse(
            group.permissions.filter(
                content_type__app_label="shop",
                codename="add_store",
            ).exists()
        )

    def test_checkout_without_email(self):
        """Check that checkout succeeds without an email address."""

        self.buyer.email = ""
        self.buyer.save()

        self.client.force_login(self.buyer)

        self.client.post(
            reverse("add_to_cart", args=[self.product.id]),
            {"quantity": 2},
        )

        response = self.client.post(reverse("checkout"))

        self.assertEqual(response.status_code, 200)

        self.assertTrue(
            Purchase.objects.filter(
                buyer=self.buyer,
                product=self.product,
            ).exists()
        )

        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 8)

    # Tests whether the homepage loads correctly.
    def test_home_page(self):
        response = self.client.get(reverse("home"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.product.name)

    # Tests whether a buyer can log in.
    def test_buyer_login(self):
        logged_in = self.client.login(
            username="testbuyer", password="BuyerTest123!"
        )

        self.assertTrue(logged_in)

    # Checks that buyers cannot access the vendor dashboard.
    def test_vendor_access_denied(self):
        self.client.force_login(self.buyer)

        response = self.client.get(reverse("vendor_dashboard"))

        self.assertEqual(response.status_code, 403)

    # Tests adding a product to the shopping cart.
    def test_add_to_cart(self):
        self.client.force_login(self.buyer)

        self.client.post(
            reverse("add_to_cart", args=[self.product.id]), {"quantity": 2}
        )

        cart = self.client.session.get("cart", {})

        self.assertEqual(cart[str(self.product.id)], 2)

    # Checks that buyers cannot order more than the available stock.
    def test_insufficient_stock(self):
        self.client.force_login(self.buyer)

        self.client.post(
            reverse("add_to_cart", args=[self.product.id]), {"quantity": 20}
        )

        cart = self.client.session.get("cart", {})

        self.assertNotIn(str(self.product.id), cart)

    # Tests checkout, stock updates and invoice generation.
    def test_checkout(self):
        self.client.force_login(self.buyer)

        self.client.post(
            reverse("add_to_cart", args=[self.product.id]), {"quantity": 2}
        )

        response = self.client.post(reverse("checkout"))

        self.product.refresh_from_db()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.product.stock, 8)
        self.assertEqual(Purchase.objects.count(), 1)
        self.assertEqual(self.client.session.get("cart"), {})

        # Checks that the invoice email was generated.
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [self.buyer.email])

    # Tests a review from a buyer who purchased the product.
    def test_verified_review(self):
        Purchase.objects.create(
            buyer=self.buyer,
            product=self.product,
            product_name=self.product.name,
            quantity=1,
            price=self.product.price,
        )

        self.client.force_login(self.buyer)

        self.client.post(
            reverse("product_detail", args=[self.product.id]),
            {"rating": 5, "comment": "Excellent product."},
        )

        review = Review.objects.get(buyer=self.buyer, product=self.product)

        self.assertTrue(review.verified)

    # Tests a review from a buyer who has not purchased the product.
    def test_unverified_review(self):
        self.client.force_login(self.buyer)

        self.client.post(
            reverse("product_detail", args=[self.product.id]),
            {"rating": 4, "comment": "Good product."},
        )

        review = Review.objects.get(buyer=self.buyer, product=self.product)

        self.assertFalse(review.verified)

    # Checks that an expired password reset token is invalid.
    def test_expired_reset_token(self):
        token = ResetToken.objects.create(
            user=self.buyer,
            token="expired-test-token",
            expiry=datetime(2020, 1, 1, tzinfo=timezone.utc),
        )

        self.assertFalse(token.is_valid())

    # Checks that a previously used token cannot be reused.
    def test_used_reset_token(self):
        token = ResetToken.objects.create(
            user=self.buyer,
            token="used-test-token",
            expiry=datetime(2099, 1, 1, tzinfo=timezone.utc),
            used=True,
        )

        self.assertFalse(token.is_valid())

    # Checks that an unused and unexpired token is valid.
    def test_valid_reset_token(self):
        token = ResetToken.objects.create(
            user=self.buyer,
            token="valid-test-token",
            expiry=datetime(2099, 1, 1, tzinfo=timezone.utc),
        )

        self.assertTrue(token.is_valid())
