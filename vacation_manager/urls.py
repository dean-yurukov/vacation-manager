"""URL configuration for the Vacation Manager project.

Uploaded sick notes are deliberately NOT served from MEDIA_URL; they are only
available through the permission-checked view leaves:attachment.
"""

from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("core.urls")),
    path("", include("accounts.urls")),
    path("teams/", include("teams.urls")),
    path("projects/", include("projects.urls")),
    path("leaves/", include("leaves.urls")),
]
