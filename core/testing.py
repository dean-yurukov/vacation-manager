"""Helpers shared by the test suites of all apps."""

import shutil
import tempfile
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.utils import timezone

from accounts.models import Role

TEST_PASSWORD = "Correct-Horse-Battery-9"

PDF_BYTES = b"%PDF-1.4\n%test\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n"


def make_user(username, role=Role.DEVELOPER, team=None, **extra):
    User = get_user_model()
    return User.objects.create_user(
        username=username,
        password=TEST_PASSWORD,
        first_name=extra.pop("first_name", username.split(".")[0].capitalize()),
        last_name=extra.pop("last_name", "Tester"),
        role=Role.objects.get(name=role),
        team=team,
        **extra,
    )


def next_weekday(days_ahead=7, weekday=0):
    """The first given weekday (0 = Monday) at least ``days_ahead`` days from today."""
    day = timezone.localdate() + timedelta(days=days_ahead)
    while day.weekday() != weekday:
        day += timedelta(days=1)
    return day


def pdf_upload(name="note.pdf", content=PDF_BYTES):
    return SimpleUploadedFile(name, content, content_type="application/pdf")


class MediaTestCase(TestCase):
    """A TestCase whose uploaded files go to a throw-away folder."""

    @classmethod
    def setUpClass(cls):
        cls._media_root = tempfile.mkdtemp(prefix="vacation-test-media-")
        cls._media_override = override_settings(MEDIA_ROOT=cls._media_root)
        cls._media_override.enable()
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        cls._media_override.disable()
        shutil.rmtree(cls._media_root, ignore_errors=True)
