from django.conf import settings
from django.core.validators import MinLengthValidator
from django.db import models
from django.db.models.functions import Lower
from django.urls import reverse


class Team(models.Model):
    """A group of people working on one project, led by a team lead.

    Members are the users whose ``team`` points here (``team.members``).
    """

    name = models.CharField(max_length=100, validators=[MinLengthValidator(2)])
    project = models.ForeignKey(
        "projects.Project",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="teams",
        help_text="The project this team works on.",
    )
    leader = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="led_team",
        verbose_name="team lead",
    )

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                Lower("name"),
                name="unique_team_name_ci",
                violation_error_message="A team with this name already exists.",
            ),
        ]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("teams:detail", args=[self.pk])
