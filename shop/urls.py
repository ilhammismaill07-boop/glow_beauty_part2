from django.urls import path
from . import views

urlpatterns = [
    # General pages and authentication.
    path("", views.home, name="home"),
    path("register/", views.register, name="register"),
    path("login/", views.user_login, name="login"),
    path("logout/", views.user_logout, name="logout"),
    # Vendor dashboard.
    path("vendor/", views.vendor_dashboard, name="vendor_dashboard"),
    # Store management.
    path("stores/create/", views.create_store, name="create_store"),
    path("stores/<int:store_id>/edit/", views.edit_store, name="edit_store"),
    path(
        "stores/<int:store_id>/delete/",
        views.delete_store,
        name="delete_store",
    ),
    # Product management.
    path(
        "stores/<int:store_id>/products/add/",
        views.add_product,
        name="add_product",
    ),
    path(
        "products/<int:product_id>/edit/",
        views.edit_product,
        name="edit_product",
    ),
    path(
        "products/<int:product_id>/delete/",
        views.delete_product,
        name="delete_product",
    ),
    # Shopping cart and checkout.
    path("cart/", views.view_cart, name="view_cart"),
    path("cart/add/<int:product_id>/", views.add_to_cart, name="add_to_cart"),
    path(
        "cart/remove/<int:product_id>/",
        views.remove_from_cart,
        name="remove_from_cart",
    ),
    path("checkout/", views.checkout, name="checkout"),
    # Product details and reviews.
    path(
        "products/<int:product_id>/",
        views.product_detail,
        name="product_detail",
    ),
    # Password recovery.
    path(
        "password-reset/",
        views.password_reset_request,
        name="password_reset_request",
    ),
    path(
        "password-reset/<str:token>/",
        views.reset_password,
        name="reset_password",
    ),
    # REST API endpoints
    path(
        "api/vendors/<int:vendor_id>/stores/",
        views.api_vendor_stores,
        name="api_vendor_stores",
    ),
    path(
        "api/stores/",
        views.api_create_store,
        name="api_create_store",
    ),
    path(
        "api/stores/<int:store_id>/products/",
        views.api_store_products,
        name="api_store_products",
    ),
    path(
        "api/products/<int:product_id>/reviews/",
        views.api_product_reviews,
        name="api_product_reviews",
    ),
    path("reddit/", views.reddit_feed, name="reddit_feed"),
]
