from importlib import import_module

from django.apps import AppConfig


class CoursesConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    verbose_name = "교육"
    name = "courses"

    def ready(self) -> None:
        import_module("courses.receivers")
