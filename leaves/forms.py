from datetime import timedelta

from django import forms
from django.conf import settings
from django.core.files.uploadedfile import UploadedFile
from django.utils import timezone

from core.forms import BootstrapFormMixin, DateInput, SearchInput

from .models import LeaveRequest, LeaveType
from .validators import validate_sick_note_upload

MAX_DAYS_PER_REQUEST = 365
MAX_DAYS_IN_ADVANCE = 365
MAX_SICK_BACKDATE_DAYS = 30

DATE_WIDGETS = {"start_date": DateInput(), "end_date": DateInput()}
DATE_LABELS = {"start_date": "From", "end_date": "To"}


class LeaveRequestForm(BootstrapFormMixin, forms.ModelForm):
    """Paid and unpaid leave: a period of days, or a single half day."""

    too_early_message = "Paid and unpaid leave cannot start in the past."

    class Meta:
        model = LeaveRequest
        fields = ("start_date", "end_date", "half_day")
        widgets = DATE_WIDGETS
        labels = {**DATE_LABELS, "half_day": "Half day only"}
        help_texts = {
            "half_day": "For half a day off. The start and end date must be the same day."
        }

    def __init__(self, *args, requester, leave_type, **kwargs):
        super().__init__(*args, **kwargs)
        self.instance.requester = requester
        self.instance.leave_type = leave_type
        # Hints for the browser's date picker; the server checks the same rules.
        today = timezone.localdate()
        earliest = self.earliest_start(today).isoformat()
        latest = (today + timedelta(days=MAX_DAYS_IN_ADVANCE)).isoformat()
        self.fields["start_date"].widget.attrs.update(min=earliest, max=latest)
        self.fields["end_date"].widget.attrs.update(min=earliest)

    def earliest_start(self, today):
        return today

    def clean(self):
        cleaned_data = super().clean()
        start = cleaned_data.get("start_date")
        end = cleaned_data.get("end_date")
        if start is None or end is None:
            return cleaned_data

        if end < start:
            self.add_error("end_date", "The end date cannot be before the start date.")
            return cleaned_data

        today = timezone.localdate()
        if start < self.earliest_start(today):
            self.add_error("start_date", self.too_early_message)
        elif start > today + timedelta(days=MAX_DAYS_IN_ADVANCE):
            self.add_error("start_date", "Leave can be requested at most one year in advance.")
        if (end - start).days + 1 > MAX_DAYS_PER_REQUEST:
            self.add_error(
                "end_date", f"One request can cover at most {MAX_DAYS_PER_REQUEST} days."
            )
        self.clean_period(cleaned_data, start, end)

        if not self.errors:
            self.check_overlap(start, end)
        return cleaned_data

    def clean_period(self, cleaned_data, start, end):
        if cleaned_data.get("half_day") and start != end:
            self.add_error("half_day", "A half-day leave must start and end on the same day.")
        days = ((start + timedelta(days=offset)) for offset in range((end - start).days + 1))
        if not any(day.weekday() < 5 for day in days):
            self.add_error(
                "end_date", "These dates fall on a weekend. Include at least one working day."
            )

    def check_overlap(self, start, end):
        others = LeaveRequest.objects.filter(requester=self.instance.requester).overlapping(start, end)
        if self.instance.pk:
            others = others.exclude(pk=self.instance.pk)
        clash = others.order_by("start_date").first()
        if clash is not None:
            self.add_error(
                None,
                f"These dates overlap your {clash.get_leave_type_display().lower()} "
                f"({clash.period_display}). Change the dates or edit that request instead.",
            )


class SickLeaveForm(LeaveRequestForm):
    """Sick leave: a sick note is required and there is no half-day option."""

    too_early_message = f"Sick leave can be backdated by at most {MAX_SICK_BACKDATE_DAYS} days."

    class Meta(LeaveRequestForm.Meta):
        fields = ("start_date", "end_date", "attachment")
        widgets = {
            **DATE_WIDGETS,
            "attachment": forms.FileInput(attrs={"accept": ".pdf,.jpg,.jpeg,.png"}),
        }
        labels = {**DATE_LABELS, "attachment": "Sick note"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        attachment = self.fields["attachment"]
        attachment.required = True
        limit = f"PDF, JPG or PNG, up to {settings.VACATION_MAX_ATTACHMENT_MB} MB"
        if self.instance.pk and self.instance.attachment:
            attachment.help_text = f"A sick note is attached. Choose a file only to replace it ({limit})."
        else:
            attachment.help_text = f"A scan or photo of the sick note ({limit})."

    def earliest_start(self, today):
        return today - timedelta(days=MAX_SICK_BACKDATE_DAYS)

    def clean_attachment(self):
        upload = self.cleaned_data.get("attachment")
        if isinstance(upload, UploadedFile):
            validate_sick_note_upload(upload)
        return upload

    def clean_period(self, cleaned_data, start, end):
        # Sick leave may include weekends and is always taken in whole days.
        pass


FORM_CLASSES = {
    LeaveType.PAID: LeaveRequestForm,
    LeaveType.UNPAID: LeaveRequestForm,
    LeaveType.SICK: SickLeaveForm,
}


def form_class_for(leave_type):
    return FORM_CLASSES[LeaveType(leave_type)]


STATUS_CHOICES = [("", "Any status"), ("pending", "Pending"), ("approved", "Approved")]


class LeaveFilterForm(BootstrapFormMixin, forms.Form):
    created_after = forms.DateField(
        label="Created on or after", required=False, widget=DateInput()
    )
    leave_type = forms.ChoiceField(
        label="Type", required=False, choices=[("", "All types"), *LeaveType.choices]
    )
    status = forms.ChoiceField(label="Status", required=False, choices=STATUS_CHOICES)


class ApprovalFilterForm(LeaveFilterForm):
    q = forms.CharField(
        label="Employee",
        required=False,
        max_length=100,
        widget=SearchInput(attrs={"placeholder": "Name or username"}),
    )

    field_order = ["q", "created_after", "leave_type", "status"]


def filter_leave_requests(queryset, data):
    """Apply the fields of LeaveFilterForm to a LeaveRequest queryset."""
    if data.get("created_after"):
        queryset = queryset.filter(created_at__date__gte=data["created_after"])
    if data.get("leave_type"):
        queryset = queryset.filter(leave_type=data["leave_type"])
    if data.get("status") == "pending":
        queryset = queryset.pending()
    elif data.get("status") == "approved":
        queryset = queryset.approved()
    return queryset
