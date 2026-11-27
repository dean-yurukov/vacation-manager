from django.apps import AppConfig


class LeavesConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "leaves"
    verbose_name = "Leave requests"

    def ready(self):
        from . import signals  # noqa: F401  (connects the signal receivers)
