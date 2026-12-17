"""Configuration for the Glow Beauty shop application."""

from django.apps import AppConfig


class ShopConfig(AppConfig):
    """Configures the shop application."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "shop"

    def ready(self):
        """Load signals when the application starts."""
        from . import signals  # noqa: F401
