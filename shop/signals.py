"""Sets up user groups and permissions for Glow Beauty."""

from django.contrib.auth.models import Group, Permission
from django.db.models.signals import post_migrate
from django.dispatch import receiver


@receiver(post_migrate)
def create_user_groups(sender, **kwargs):
    """Create vendor and buyer groups after database migrations."""

    if sender.name != "shop":
        return

    vendors, created = Group.objects.get_or_create(name="Vendors")

    buyers, created = Group.objects.get_or_create(name="Buyers")

    vendor_permissions = Permission.objects.filter(
        content_type__app_label="shop",
        codename__in=[
            "add_store",
            "view_store",
            "change_store",
            "delete_store",
            "add_product",
            "view_product",
            "change_product",
            "delete_product",
        ],
    )

    buyer_permissions = Permission.objects.filter(
        content_type__app_label="shop",
        codename__in=[
            "view_store",
            "view_product",
            "add_purchase",
            "view_purchase",
            "add_review",
            "view_review",
        ],
    )

    vendors.permissions.set(vendor_permissions)
    buyers.permissions.set(buyer_permissions)
