from django.db import migrations

# The built-in roles from the specification. Permissions in the app rely on
# these names, so they are created with the database and cannot be removed.
DEFAULT_ROLES = ("CEO", "Team Lead", "Developer", "Unassigned")


def create_default_roles(apps, schema_editor):
    Role = apps.get_model("accounts", "Role")
    for name in DEFAULT_ROLES:
        Role.objects.get_or_create(name=name)


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0002_initial"),
    ]

    operations = [
        migrations.RunPython(create_default_roles, migrations.RunPython.noop),
    ]
