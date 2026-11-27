from django.contrib.auth.models import AbstractUser
from django.contrib.auth.models import UserManager as DjangoUserManager
from django.contrib.auth.validators import UnicodeUsernameValidator
from django.core.exceptions import ObjectDoesNotExist
from django.core.validators import MinLengthValidator
from django.db import models
from django.db.models.functions import Lower
from django.urls import reverse
from django.utils import timezone

from core.validators import person_name_validator


class Role(models.Model):
    """A job role. The four built-in roles drive permissions; CEOs may add more."""

    CEO = "CEO"
    TEAM_LEAD = "Team Lead"
    DEVELOPER = "Developer"
    UNASSIGNED = "Unassigned"
    SYSTEM_ROLES = (CEO, TEAM_LEAD, DEVELOPER, UNASSIGNED)

    name = models.CharField(
        max_length=50,
        validators=[MinLengthValidator(2)],
        help_text="2 to 50 characters.",
    )

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                Lower("name"),
                name="unique_role_name_ci",
                violation_error_message="A role with this name already exists.",
            ),
        ]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("accounts:role_detail", args=[self.pk])

    @property
    def is_system(self):
        """Built-in roles cannot be renamed or deleted because permissions depend on them."""
        return self.name in self.SYSTEM_ROLES


def get_unassigned_role():
    role, _ = Role.objects.get_or_create(name=Role.UNASSIGNED)
    return role


class UserManager(DjangoUserManager):
    def get_queryset(self):
        # The role is needed on almost every page (permissions), so fetch it up front.
        return super().get_queryset().select_related("role")

    def create_superuser(self, username, email=None, password=None, **extra_fields):
        # A superuser runs the whole organisation, so give them the CEO role.
        if "role" not in extra_fields and "role_id" not in extra_fields:
            extra_fields["role"] = Role.objects.get_or_create(name=Role.CEO)[0]
        return super().create_superuser(username, email, password, **extra_fields)


class User(AbstractUser):
    username = models.CharField(
        "username",
        max_length=30,
        unique=True,
        validators=[UnicodeUsernameValidator(), MinLengthValidator(3)],
        help_text="3 to 30 characters: letters, digits and @ . + - _ only.",
        error_messages={"unique": "A user with that username already exists."},
    )
    first_name = models.CharField("first name", max_length=50, validators=[person_name_validator])
    last_name = models.CharField("last name", max_length=50, validators=[person_name_validator])
    # Users without a role (e.g. self sign-up) get "Unassigned" when saved.
    # Deleting a custom role moves its users to "Unassigned" as well.
    role = models.ForeignKey(
        Role,
        on_delete=models.SET(get_unassigned_role),
        related_name="users",
    )
    team = models.ForeignKey(
        "teams.Team",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="members",
    )

    REQUIRED_FIELDS = ["first_name", "last_name"]

    objects = UserManager()

    class Meta:
        ordering = ["first_name", "last_name", "username"]

    def __str__(self):
        return self.get_full_name() or self.username

    def get_absolute_url(self):
        return reverse("accounts:user_detail", args=[self.pk])

    # --- Roles -------------------------------------------------------------

    def has_role(self, name):
        return self.role_id is not None and self.role.name == name

    @property
    def is_ceo(self):
        return self.has_role(Role.CEO)

    @property
    def is_team_lead(self):
        return self.has_role(Role.TEAM_LEAD)

    @property
    def is_unassigned(self):
        return self.has_role(Role.UNASSIGNED)

    @property
    def led_team_or_none(self):
        try:
            return self.led_team
        except ObjectDoesNotExist:
            return None

    @property
    def is_approver(self):
        """CEOs review everyone's leave; team leads review their own team's leave."""
        return self.is_ceo or (self.is_team_lead and self.led_team_or_none is not None)

    # --- Leave -------------------------------------------------------------

    def is_on_leave(self, day=None):
        day = day or timezone.localdate()
        return self.leave_requests.on_day(day).exists()

    # --- Consistency -------------------------------------------------------

    def save(self, *args, **kwargs):
        if self.role_id is None:
            self.role = get_unassigned_role()
        super().save(*args, **kwargs)
        update_fields = kwargs.get("update_fields")
        if update_fields is None or {"role", "team"} & set(update_fields):
            self._sync_team_leadership()

    def _sync_team_leadership(self):
        """A team lead must have the Team Lead role and be a member of the team they lead."""
        from teams.models import Team

        led = Team.objects.filter(leader=self)
        if self.is_team_lead:
            # exclude(pk=None) keeps every row, so a lead without a team loses the lead.
            led = led.exclude(pk=self.team_id)
        if led.update(leader=None):
            self._state.fields_cache.pop("led_team", None)
