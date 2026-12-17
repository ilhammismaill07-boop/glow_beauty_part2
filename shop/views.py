"""Views for the Glow Beauty eCommerce application."""

import hashlib
import logging
import secrets
from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import (
    login_required,
    permission_required,
)
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.models import Group, User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.mail import EmailMessage
from django.core.mail.utils import DNS_NAME
from django.db import transaction
from django.db.models import F
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST
from rest_framework import status
from rest_framework.authentication import BasicAuthentication
from rest_framework.decorators import (
    api_view,
    authentication_classes,
    permission_classes,
)
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .forms import (
    NewPasswordForm,
    PasswordResetRequestForm,
    ProductForm,
    RegistrationForm,
    ReviewForm,
    StoreForm,
)
from .functions.reddit import get_reddit_posts
from .models import Product, Purchase, ResetToken, Review, Store
from .serializers import (
    ProductSerializer,
    ReviewSerializer,
    StoreSerializer,
)

logger = logging.getLogger(__name__)


# -------------------- EMAIL FUNCTION --------------------


def send_email(subject, body, recipient):
    """Send an email using the configured email backend."""

    if not recipient:
        raise ValueError("No recipient email address was provided.")

    # Avoid invalid local hostnames during development and testing.
    if settings.EMAIL_BACKEND in (
        "django.core.mail.backends.console.EmailBackend",
        "django.core.mail.backends.locmem.EmailBackend",
    ):
        DNS_NAME._fqdn = "localhost"

    email = EmailMessage(
        subject=subject,
        body=body,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[recipient],
    )

    return email.send(fail_silently=False)


# -------------------- GENERAL VIEWS --------------------


def home(request):
    """Display available products from different stores."""

    products = Product.objects.select_related("store").all()

    return render(request, "shop/home.html", {"products": products})


# -------------------- AUTHENTICATION --------------------


def register(request):
    """Register a user and assign the selected user group."""

    if request.method == "POST":
        form = RegistrationForm(request.POST)

        if form.is_valid():
            role = form.cleaned_data["role"]

            if role == "vendor":
                group_name = "Vendors"
            else:
                group_name = "Buyers"

            try:
                group = Group.objects.get(name=group_name)

            except Group.DoesNotExist:
                logger.error("User group %s is missing.", group_name)

                messages.error(
                    request,
                    "Registration is currently unavailable.",
                )

                return render(
                    request,
                    "shop/register.html",
                    {"form": form},
                )

            with transaction.atomic():
                user = form.save()
                user.groups.add(group)

            messages.success(request, "Your account has been created.")

            return redirect("login")

    else:
        form = RegistrationForm()

    return render(request, "shop/register.html", {"form": form})


def user_login(request):
    """Authenticate a user and start a login session."""

    if request.method == "POST":
        form = AuthenticationForm(request, data=request.POST)

        if form.is_valid():
            user = form.get_user()
            login(request, user)

            messages.success(request, "You are now logged in.")

            return redirect("home")

    else:
        form = AuthenticationForm()

    return render(request, "shop/login.html", {"form": form})


@login_required
@require_POST
def user_logout(request):
    """End the current user's login session."""

    logout(request)

    messages.success(request, "You have been logged out.")

    return redirect("login")


# -------------------- VENDOR DASHBOARD --------------------


@login_required
@permission_required("shop.add_store", raise_exception=True)
def vendor_dashboard(request):
    """Display stores belonging to the logged-in vendor."""

    stores = Store.objects.filter(vendor=request.user).prefetch_related(
        "product_set"
    )

    return render(request, "shop/vendor_dashboard.html", {"stores": stores})


# -------------------- STORE MANAGEMENT --------------------


@login_required
@permission_required("shop.add_store", raise_exception=True)
def create_store(request):
    """Allow a vendor to create a new store."""

    if request.method == "POST":
        form = StoreForm(request.POST)

        if form.is_valid():
            store = form.save(commit=False)
            store.vendor = request.user
            store.save()

            messages.success(request, "Store created successfully.")

            return redirect("vendor_dashboard")

    else:
        form = StoreForm()

    return render(
        request,
        "shop/manage_form.html",
        {"form": form, "heading": "Create Store"},
    )


@login_required
@permission_required("shop.change_store", raise_exception=True)
def edit_store(request, store_id):
    """Allow a vendor to update one of their stores."""

    store = get_object_or_404(Store, id=store_id, vendor=request.user)

    if request.method == "POST":
        form = StoreForm(request.POST, instance=store)

        if form.is_valid():
            form.save()

            messages.success(request, "Store updated successfully.")

            return redirect("vendor_dashboard")

    else:
        form = StoreForm(instance=store)

    return render(
        request,
        "shop/manage_form.html",
        {"form": form, "heading": "Edit Store"},
    )


@login_required
@permission_required("shop.delete_store", raise_exception=True)
def delete_store(request, store_id):
    """Remove a store after confirmation from its vendor."""

    store = get_object_or_404(Store, id=store_id, vendor=request.user)

    if request.method == "POST":
        store.delete()

        messages.success(request, "Store deleted successfully.")

        return redirect("vendor_dashboard")

    return render(
        request,
        "shop/confirm_delete.html",
        {
            "item": store,
            "heading": "Delete Store",
            "warning": "All products in this store will also be deleted.",
        },
    )


# -------------------- PRODUCT MANAGEMENT --------------------


@login_required
@permission_required("shop.add_product", raise_exception=True)
def add_product(request, store_id):
    """Allow a vendor to add a product to their store."""

    store = get_object_or_404(Store, id=store_id, vendor=request.user)

    if request.method == "POST":
        form = ProductForm(request.POST)

        if form.is_valid():
            product = form.save(commit=False)
            product.store = store
            product.save()

            messages.success(request, "Product added successfully.")

            return redirect("vendor_dashboard")

    else:
        form = ProductForm()

    return render(
        request,
        "shop/manage_form.html",
        {"form": form, "heading": "Add Product"},
    )


@login_required
@permission_required("shop.change_product", raise_exception=True)
def edit_product(request, product_id):
    """Allow a vendor to update a product in their store."""

    product = get_object_or_404(
        Product, id=product_id, store__vendor=request.user
    )

    if request.method == "POST":
        form = ProductForm(request.POST, instance=product)

        if form.is_valid():
            form.save()

            messages.success(request, "Product updated successfully.")

            return redirect("vendor_dashboard")

    else:
        form = ProductForm(instance=product)

    return render(
        request,
        "shop/manage_form.html",
        {"form": form, "heading": "Edit Product"},
    )


@login_required
@permission_required("shop.delete_product", raise_exception=True)
def delete_product(request, product_id):
    """Remove a product after confirmation from its vendor."""

    product = get_object_or_404(
        Product, id=product_id, store__vendor=request.user
    )

    if request.method == "POST":
        product.delete()

        messages.success(request, "Product deleted successfully.")

        return redirect("vendor_dashboard")

    return render(
        request,
        "shop/confirm_delete.html",
        {
            "item": product,
            "heading": "Delete Product",
            "warning": "This product will be removed from your store.",
        },
    )


# -------------------- SHOPPING CART --------------------


@login_required
@permission_required("shop.add_purchase", raise_exception=True)
@require_POST
def add_to_cart(request, product_id):
    """Add a product to the buyer's session cart."""

    product = get_object_or_404(Product, id=product_id)

    cart = request.session.get("cart", {})
    product_key = str(product.id)

    # Validate the requested quantity.
    try:
        quantity = int(request.POST.get("quantity", 1))

        if quantity < 1:
            raise ValueError

    except (ValueError, TypeError):
        messages.error(request, "Please enter a valid quantity.")

        return redirect("home")

    current_quantity = cart.get(product_key, 0)
    new_quantity = current_quantity + quantity

    # Check whether enough stock is available.
    if new_quantity > product.stock:
        messages.error(request, "There is not enough stock available.")

        return redirect("home")

    cart[product_key] = new_quantity
    request.session["cart"] = cart

    messages.success(request, "Product added to your cart.")

    return redirect("home")


@login_required
@permission_required("shop.add_purchase", raise_exception=True)
def view_cart(request):
    """Display cart products and calculate the total cost."""

    cart = request.session.get("cart", {})
    cart_items = []
    total = Decimal("0.00")

    products = Product.objects.filter(id__in=cart.keys()).select_related(
        "store"
    )

    # Calculate the subtotal for each product.
    for product in products:
        quantity = cart[str(product.id)]
        subtotal = product.price * quantity
        total += subtotal

        cart_items.append(
            {
                "product": product,
                "quantity": quantity,
                "subtotal": subtotal,
            }
        )

    # Remove products that no longer exist.
    available_ids = {str(product.id) for product in products}

    updated_cart = {
        key: quantity for key, quantity in cart.items() if key in available_ids
    }

    request.session["cart"] = updated_cart

    return render(
        request,
        "shop/cart.html",
        {
            "cart_items": cart_items,
            "total": total,
        },
    )


@login_required
@permission_required("shop.add_purchase", raise_exception=True)
@require_POST
def remove_from_cart(request, product_id):
    """Remove a product from the buyer's shopping cart."""

    cart = request.session.get("cart", {})
    product_key = str(product_id)

    if product_key in cart:
        del cart[product_key]
        request.session["cart"] = cart

        messages.success(request, "Product removed from your cart.")

    return redirect("view_cart")


# -------------------- CHECKOUT AND INVOICE --------------------


@login_required
@permission_required("shop.add_purchase", raise_exception=True)
@require_POST
def checkout(request):
    """Complete a purchase, update stock and generate an invoice."""

    cart = request.session.get("cart", {})

    if not cart:
        messages.error(request, "Your shopping cart is empty.")

        return redirect("view_cart")

    invoice_items = []
    purchases = []
    total = Decimal("0.00")

    try:
        # Ensure all purchase changes succeed together.
        with transaction.atomic():

            # Lock product rows during checkout.
            products = list(
                Product.objects.select_for_update()
                .filter(id__in=cart.keys())
                .order_by("id")
            )

            if len(products) != len(cart):
                raise ValueError(
                    "A product in your cart is no longer available."
                )

            for product in products:
                quantity = cart[str(product.id)]

                if quantity < 1:
                    raise ValueError("Invalid product quantity.")

                # Update stock only when enough stock is available.
                updated = Product.objects.filter(
                    id=product.id,
                    stock__gte=quantity,
                ).update(stock=F("stock") - quantity)

                if not updated:
                    raise ValueError(f"Insufficient stock for {product.name}.")

                subtotal = product.price * quantity
                total += subtotal

                # Prepare the purchase records.
                purchases.append(
                    Purchase(
                        buyer=request.user,
                        product=product,
                        product_name=product.name,
                        quantity=quantity,
                        price=product.price,
                    )
                )

                invoice_items.append(
                    {
                        "name": product.name,
                        "quantity": quantity,
                        "price": product.price,
                        "subtotal": subtotal,
                    }
                )

            # Save purchase records together.
            Purchase.objects.bulk_create(purchases)

    except ValueError as error:
        messages.error(request, str(error))

        return redirect("view_cart")

    # Clear the cart after a successful purchase.
    request.session["cart"] = {}

    # Build the invoice for the buyer.
    invoice = (
        "Glow Beauty - Purchase Invoice\n\n"
        f"Customer: {request.user.username}\n"
        f"Email: {request.user.email}\n\n"
        "Purchased items:\n"
    )

    for item in invoice_items:
        invoice += (
            f"{item['name']} x {item['quantity']} - "
            f"R{item['subtotal']:.2f}\n"
        )

    invoice += f"\nTotal: R{total:.2f}\n\n"
    invoice += "Thank you for shopping at Glow Beauty!"

    # Check whether the buyer has an email address.
    if not request.user.email:
        messages.warning(
            request,
            "Purchase completed, but no email address is available.",
        )

    else:
        try:
            sent = send_email(
                subject="Glow Beauty Purchase Invoice",
                body=invoice,
                recipient=request.user.email,
            )

            if not sent:
                raise ValueError("Invoice email was not sent.")

            messages.success(request, "Purchase completed successfully.")

        except Exception as error:
            logger.error("Invoice email error: %s", error)

            warning = "Purchase completed, but the invoice was not emailed."
            messages.warning(request, warning)

    return render(
        request,
        "shop/invoice.html",
        {
            "invoice_items": invoice_items,
            "total": total,
        },
    )


# -------------------- PRODUCT REVIEWS --------------------


def product_detail(request, product_id):
    """Display product details and allow buyers to submit reviews."""

    product = get_object_or_404(
        Product.objects.select_related("store"),
        id=product_id,
    )

    reviews = (
        Review.objects.filter(product=product)
        .select_related("buyer")
        .order_by("-date_created")
    )

    form = ReviewForm()

    if request.method == "POST":

        # Check whether the user can submit reviews.
        if not request.user.is_authenticated:
            return redirect("login")

        if not request.user.has_perm("shop.add_review"):
            messages.error(request, "Only buyers can submit product reviews.")

            return redirect("home")

        form = ReviewForm(request.POST)

        if form.is_valid():
            with transaction.atomic():

                # Lock the buyer's row to prevent simultaneous reviews.
                User.objects.select_for_update().get(id=request.user.id)

                # Limit reviews to one per buyer and product each day.
                already_reviewed = Review.objects.filter(
                    buyer=request.user,
                    product=product,
                    date_created__date=timezone.localdate(),
                ).exists()

                if already_reviewed:
                    messages.error(
                        request,
                        "You have already reviewed this product today.",
                    )

                    return redirect(
                        "product_detail",
                        product_id=product.id,
                    )

                review = form.save(commit=False)
                review.buyer = request.user
                review.product = product

                # Check whether the buyer has purchased the product.
                review.verified = Purchase.objects.filter(
                    buyer=request.user,
                    product=product,
                ).exists()

                review.save()

            messages.success(
                request,
                "Your review has been submitted successfully.",
            )

            return redirect("product_detail", product_id=product.id)

    return render(
        request,
        "shop/product_detail.html",
        {
            "product": product,
            "reviews": reviews,
            "form": form,
        },
    )


# -------------------- PASSWORD RECOVERY --------------------


def password_reset_request(request):
    """Generate a secure password reset token and email the link."""

    if request.method == "POST":
        form = PasswordResetRequestForm(request.POST)

        if form.is_valid():
            email = form.cleaned_data["email"]

            user = User.objects.filter(
                email__iexact=email,
                is_active=True,
            ).first()

            if user:
                # Generate a secure random token.
                token = secrets.token_urlsafe(32)

                # Store a hashed version of the token.
                token_hash = hashlib.sha256(token.encode()).hexdigest()

                expiry = timezone.now() + timedelta(
                    seconds=settings.PASSWORD_RESET_TIMEOUT
                )

                with transaction.atomic():

                    # Invalidate previous unused reset tokens.
                    ResetToken.objects.filter(user=user, used=False).update(
                        used=True
                    )

                    ResetToken.objects.create(
                        user=user,
                        token=token_hash,
                        expiry=expiry,
                    )

                # Build the password reset URL.
                reset_url = request.build_absolute_uri(
                    reverse("reset_password", kwargs={"token": token})
                )

                expiry_minutes = settings.PASSWORD_RESET_TIMEOUT // 60

                email_body = (
                    f"Hello {user.username},\n\n"
                    "A password reset was requested for your account.\n\n"
                    "Reset your password using this link:\n"
                    f"{reset_url}\n\n"
                    f"This link expires in {expiry_minutes} minutes.\n\n"
                    "If you did not request this, ignore this email.\n\n"
                    "Glow Beauty"
                )

                # Send the password reset link.
                try:
                    sent = send_email(
                        subject="Glow Beauty Password Reset",
                        body=email_body,
                        recipient=user.email,
                    )

                    if not sent:
                        logger.warning("Password reset email was not sent.")

                except Exception as error:
                    logger.error("Password reset email error: %s", error)

            # Prevent disclosure of registered email addresses.
            messages.success(
                request,
                "If an account exists, a reset link will be sent.",
            )

            return redirect("login")

    else:
        form = PasswordResetRequestForm()

    return render(request, "shop/password_reset_request.html", {"form": form})


def reset_password(request, token):
    """Validate the reset token and update the user's password."""

    token_hash = hashlib.sha256(token.encode()).hexdigest()

    reset_token = (
        ResetToken.objects.filter(token=token_hash)
        .select_related("user")
        .first()
    )

    # Reject missing, expired or previously used tokens.
    if not reset_token or not reset_token.is_valid():
        messages.error(
            request,
            "This password reset link is invalid or has expired.",
        )

        return redirect("password_reset_request")

    if request.method == "POST":
        form = NewPasswordForm(request.POST)

        if form.is_valid():
            password = form.cleaned_data["password"]

            try:
                validate_password(password, user=reset_token.user)

            except ValidationError as error:
                form.add_error("password", error)

            else:
                with transaction.atomic():

                    # Ensure the token can only be used once.
                    updated = ResetToken.objects.filter(
                        id=reset_token.id,
                        used=False,
                        expiry__gt=timezone.now(),
                    ).update(used=True)

                    if not updated:
                        messages.error(
                            request,
                            "This reset link is no longer valid.",
                        )

                        return redirect("password_reset_request")

                    user = reset_token.user

                    # Securely hash and save the new password.
                    user.set_password(password)
                    user.save(update_fields=["password"])

                    # Invalidate other outstanding reset tokens.
                    ResetToken.objects.filter(user=user, used=False).update(
                        used=True
                    )

                messages.success(
                    request,
                    "Your password has been reset successfully.",
                )

                return redirect("login")

    else:
        form = NewPasswordForm()

    return render(request, "shop/reset_password.html", {"form": form})


# -------------------- REST API VIEWS --------------------


@api_view(["GET"])
@authentication_classes([BasicAuthentication])
@permission_classes([IsAuthenticated])
def api_vendor_stores(request, vendor_id):
    """Retrieve all stores belonging to a specific vendor."""

    if not request.user.has_perm("shop.view_store"):
        return Response(
            {"error": "You do not have permission to view stores."},
            status=status.HTTP_403_FORBIDDEN,
        )

    vendor = get_object_or_404(User, id=vendor_id, groups__name="Vendors")

    stores = Store.objects.filter(vendor=vendor)
    serializer = StoreSerializer(stores, many=True)

    return Response(serializer.data, status=status.HTTP_200_OK)


@api_view(["POST"])
@authentication_classes([BasicAuthentication])
@permission_classes([IsAuthenticated])
def api_create_store(request):
    """Allow an authenticated vendor to create a new store."""

    if not request.user.has_perm("shop.add_store"):
        return Response(
            {"error": "Only authorised vendors can create stores."},
            status=status.HTTP_403_FORBIDDEN,
        )

    serializer = StoreSerializer(data=request.data)

    if serializer.is_valid():
        serializer.save(vendor=request.user)

        return Response(
            serializer.data,
            status=status.HTTP_201_CREATED,
        )

    return Response(
        serializer.errors,
        status=status.HTTP_400_BAD_REQUEST,
    )


@api_view(["GET", "POST"])
@authentication_classes([BasicAuthentication])
@permission_classes([IsAuthenticated])
def api_store_products(request, store_id):
    """Retrieve store products or add a product to an owned store."""

    if request.method == "GET":
        if not request.user.has_perm("shop.view_product"):
            return Response(
                {"error": "You cannot view products."},
                status=status.HTTP_403_FORBIDDEN,
            )

        store = get_object_or_404(Store, id=store_id)
        products = Product.objects.filter(store=store)
        serializer = ProductSerializer(products, many=True)

        return Response(
            serializer.data,
            status=status.HTTP_200_OK,
        )

    if not request.user.has_perm("shop.add_product"):
        return Response(
            {"error": "Only authorised vendors can add products."},
            status=status.HTTP_403_FORBIDDEN,
        )

    store = get_object_or_404(Store, id=store_id)

    # Prevent vendors from adding products to another vendor's store.
    if store.vendor_id != request.user.id:
        return Response(
            {"error": "You do not own this store."},
            status=status.HTTP_403_FORBIDDEN,
        )

    serializer = ProductSerializer(data=request.data)

    if serializer.is_valid():
        serializer.save(store=store)

        return Response(
            serializer.data,
            status=status.HTTP_201_CREATED,
        )

    return Response(
        serializer.errors,
        status=status.HTTP_400_BAD_REQUEST,
    )


@api_view(["GET"])
@authentication_classes([BasicAuthentication])
@permission_classes([IsAuthenticated])
def api_product_reviews(request, product_id):
    """Allow vendors to retrieve reviews for their own products."""

    if not request.user.groups.filter(name="Vendors").exists():
        return Response(
            {"error": "Only vendors can retrieve reviews here."},
            status=status.HTTP_403_FORBIDDEN,
        )

    product = get_object_or_404(
        Product.objects.select_related("store"),
        id=product_id,
    )

    if product.store.vendor_id != request.user.id:
        return Response(
            {"error": "You do not own this product."},
            status=status.HTTP_403_FORBIDDEN,
        )

    reviews = Review.objects.filter(product=product)
    serializer = ReviewSerializer(reviews, many=True)

    return Response(serializer.data, status=status.HTTP_200_OK)


# -------------------- REDDIT FEED --------------------


def reddit_feed(request):
    """Display Reddit posts from the BeautyRecommendation subreddit."""

    posts = get_reddit_posts("BeautyRecommendation")

    return render(
        request,
        "shop/reddit_feed.html",
        {
            "posts": posts,
            "feed_error": posts is None,
        },
    )
