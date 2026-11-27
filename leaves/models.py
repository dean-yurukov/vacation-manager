import uuid
from datetime import timedelta
from pathlib import Path

from django.conf import settings
from django.core.validators import FileExtensionValidator
from django.db import models
from django.db.models import F, Q
from django.urls import reverse
from django.utils import timezone

ATTACHMENT_EXTENSIONS = ("pdf", "jpg", "jpeg", "png")


class LeaveType(models.TextChoices):
    PAID = "paid", "Paid leave"
    UNPAID = "unpaid", "Unpaid leave"
    SICK = "sick", "Sick leave"


def sick_note_upload_to(instance, filename):
    """Store sick notes under a random name so the path reveals nothing."""
    extension = Path(filename).suffix.lower()
    return f"sick_notes/{timezone.now():%Y/%m}/{uuid.uuid4().hex}{extension}"


class LeaveRequestQuerySet(models.QuerySet):
    def pending(self):
        return self.filter(approved=False)

    def approved(self):
        return self.filter(approved=True)

    def on_day(self, day):
        """Approved leave covering ``day``: the requester is away that day."""
        return self.filter(approved=True, start_date__lte=day, end_date__gte=day)

    def overlapping(self, start, end):
        return self.filter(start_date__lte=end, end_date__gte=start)

    def managed_by(self, user):
        """Requests ``user`` reviews: everyone's for a CEO, their team's for a team lead."""
        if user.is_ceo:
            return self.all()
        if user.is_team_lead:
            return self.filter(requester__team__leader=user).exclude(requester=user)
        return self.none()


class LeaveRequest(models.Model):
    leave_type = models.CharField("type", max_length=10, choices=LeaveType.choices)
    start_date = models.DateField("from")
    end_date = models.DateField("to")
    created_at = models.DateTimeField("created", auto_now_add=True)
    half_day = models.BooleanField("half day", default=False)
    approved = models.BooleanField(default=False)
    requester = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="leave_requests",
    )
    attachment = models.FileField(
        "sick note",
        upload_to=sick_note_upload_to,
        blank=True,
        validators=[FileExtensionValidator(ATTACHMENT_EXTENSIONS)],
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_leave_requests",
    )
    approved_at = models.DateTimeField(null=True, blank=True)

    objects = LeaveRequestQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at", "-pk"]
        constraints = [
            models.CheckConstraint(
                condition=Q(end_date__gte=F("start_date")),
                name="leave_end_not_before_start",
                violation_error_message="The end date cannot be before the start date.",
            ),
            models.CheckConstraint(
                condition=Q(half_day=False) | Q(start_date=F("end_date")),
                name="leave_half_day_is_one_day",
                violation_error_message="A half-day leave must start and end on the same day.",
            ),
            models.CheckConstraint(
                condition=~Q(leave_type="sick") | Q(half_day=False),
                name="leave_sick_has_no_half_day",
                violation_error_message="Sick leave cannot be taken as a half day.",
            ),
        ]

    def __str__(self):
        return f"{self.get_leave_type_display()}, {self.period_display} ({self.requester})"

    def get_absolute_url(self):
        return reverse("leaves:detail", args=[self.pk])

    # --- Display helpers ---------------------------------------------------

    @property
    def is_sick(self):
        return self.leave_type == LeaveType.SICK

    @property
    def status_label(self):
        return "Approved" if self.approved else "Pending"

    @property
    def period_display(self):
        if self.start_date == self.end_date:
            text = f"{self.start_date:%d %b %Y}"
            return f"{text} (half day)" if self.half_day else text
        return f"{self.start_date:%d %b %Y} – {self.end_date:%d %b %Y}"

    @property
    def working_days(self):
        """Monday-to-Friday days in the period (0.5 for a half day)."""
        if self.half_day:
            return 0.5
        days = 0
        day = self.start_date
        while day <= self.end_date:
            if day.weekday() < 5:
                days += 1
            day += timedelta(days=1)
        return days

    # --- Permissions -------------------------------------------------------

    def is_reviewer(self, user):
        """A CEO, or the lead of the requester's team (never for their own request)."""
        if not user.is_authenticated:
            return False
        if user.is_ceo:
            return True
        if user.pk == self.requester_id or not user.is_team_lead:
            return False
        team = self.requester.team
        return team is not None and team.leader_id == user.pk

    def can_view(self, user):
        return user.is_authenticated and (user.pk == self.requester_id or self.is_reviewer(user))

    def can_edit(self, user):
        """Requesters may change their own requests until they are approved."""
        return user.is_authenticated and user.pk == self.requester_id and not self.approved

    def can_delete(self, user):
        """Requesters may withdraw their own requests until they are approved."""
        return self.can_edit(user)

    def can_approve(self, user, user_on_leave=None):
        """Approving (or rejecting) needs a higher-ranking reviewer who is at work.

        A CEO can approve any pending request: nobody ranks above a CEO. A team
        lead approves the requests of their team members, except while the lead
        is on leave; then the request goes up to a CEO.
        """
        if self.approved or not self.is_reviewer(user):
            return False
        if user.is_ceo:
            return True
        if user_on_leave is None:
            user_on_leave = user.is_on_leave()
        return not user_on_leave
