"""Unicode-aware case-insensitive search.

SQLite's built-in LOWER() and LIKE only fold ASCII letters, so searching for
"иван" would not find "Иван". The ``ulower`` transform lowers text with Python
on SQLite (and with the database's LOWER() everywhere else), which makes
``field__ulower__contains=term.lower()`` work for any alphabet.
"""

from django.db.models import Transform

SQLITE_FUNCTION_NAME = "PY_LOWER"


class UnicodeLower(Transform):
    lookup_name = "ulower"
    function = "LOWER"

    def as_sqlite(self, compiler, connection, **extra_context):
        return super().as_sql(
            compiler, connection, function=SQLITE_FUNCTION_NAME, **extra_context
        )


def _py_lower(value):
    return value.lower() if isinstance(value, str) else value


def install_sqlite_function(connection):
    if connection.vendor == "sqlite" and connection.connection is not None:
        connection.connection.create_function(
            SQLITE_FUNCTION_NAME, 1, _py_lower, deterministic=True
        )


def on_connection_created(sender, connection, **kwargs):
    install_sqlite_function(connection)
