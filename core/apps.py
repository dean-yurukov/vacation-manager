from django.apps import AppConfig


class CoreConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "core"
    verbose_name = "Core"

    def ready(self):
        from django.db import connections
        from django.db.backends.signals import connection_created
        from django.db.models import CharField, TextField

        from .lookups import UnicodeLower, install_sqlite_function, on_connection_created

        CharField.register_lookup(UnicodeLower)
        TextField.register_lookup(UnicodeLower)
        connection_created.connect(on_connection_created, dispatch_uid="core.sqlite_lower")
        # Connections opened before this app was ready need the function too.
        for connection in connections.all(initialized_only=True):
            install_sqlite_function(connection)
