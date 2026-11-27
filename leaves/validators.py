from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.template.defaultfilters import filesizeformat

# The first bytes of each accepted file type. Checking them stops, for example,
# a renamed .exe from being stored as "sick-note.pdf".
FILE_SIGNATURES = {
    ".pdf": (b"%PDF-",),
    ".png": (b"\x89PNG\r\n\x1a\n",),
    ".jpg": (b"\xff\xd8\xff",),
    ".jpeg": (b"\xff\xd8\xff",),
}


def validate_sick_note_upload(upload):
    """Validate a freshly uploaded sick note: size, extension and real content."""
    limit_mb = settings.VACATION_MAX_ATTACHMENT_MB
    if upload.size == 0:
        raise ValidationError("The file is empty.", code="empty")
    if upload.size > limit_mb * 1024 * 1024:
        raise ValidationError(
            f"The file is {filesizeformat(upload.size)}. The limit is {limit_mb} MB.",
            code="too_large",
        )
    signatures = FILE_SIGNATURES.get(Path(upload.name).suffix.lower())
    if signatures is None:
        raise ValidationError("Upload the sick note as a PDF, JPG or PNG file.", code="extension")
    upload.seek(0)
    head = upload.read(8)
    upload.seek(0)
    if not head.startswith(signatures):
        raise ValidationError(
            "This file is not a valid PDF, JPG or PNG document.", code="content"
        )
