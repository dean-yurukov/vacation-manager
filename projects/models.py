from django.core.validators import MinLengthValidator
from django.db import models
from django.db.models.functions import Lower
from django.urls import reverse


class Project(models.Model):
    """A project. The teams working on it are ``project.teams``."""

    name = models.CharField(max_length=100, validators=[MinLengthValidator(2)])
    description = models.TextField(max_length=2000)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                Lower("name"),
                name="unique_project_name_ci",
                violation_error_message="A project with this name already exists.",
            ),
        ]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("projects:detail", args=[self.pk])
