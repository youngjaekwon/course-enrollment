from importlib import import_module

from django.apps import AppConfig


class NotificationsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    verbose_name = "알림"
    name = "notifications"

    def ready(self) -> None:
        import_module("notifications.receivers")
