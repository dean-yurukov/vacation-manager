from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator

# Letters from any alphabet (Latin, Cyrillic, ...). Parts of a name may be
# separated by a single space, hyphen or apostrophe: "Anna-Maria", "O'Neil".
person_name_validator = RegexValidator(
    regex=r"^[^\W\d_]+(?:[ '\-][^\W\d_]+)*\Z",
    message=(
        "Use letters only. Parts of a name may be separated by a single space, "
        "hyphen or apostrophe."
    ),
    code="invalid_name",
)


def validate_unique_ci(model, field_name, value, instance=None, message=None):
    """Reject ``value`` if another row already uses it, ignoring letter case.

    Uses the ``ulower`` lookup (see core.lookups) so that names written in
    Cyrillic are compared case-insensitively on SQLite as well.
    """
    if not value:
        return
    queryset = model._default_manager.filter(**{f"{field_name}__ulower": value.lower()})
    if instance is not None and instance.pk is not None:
        queryset = queryset.exclude(pk=instance.pk)
    if queryset.exists():
        raise ValidationError(message or "This value is already in use.", code="unique")
