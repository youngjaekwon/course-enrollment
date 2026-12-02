from importlib import import_module

from django.apps import AppConfig


class ExportsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    verbose_name = "내보내기"
    name = "exports"

    def ready(self) -> None:
        import_module("exports.checks")
