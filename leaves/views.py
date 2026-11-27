from pathlib import Path

from django.contrib import messages
from django.contrib.auth.mixins import UserPassesTestMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.views import View
from django.views.generic import CreateView, DeleteView, DetailView, ListView, TemplateView, UpdateView

from core.mixins import DeletePageMixin, PaginatedListMixin, safe_next_url, url_with_query

from .forms import (
    MAX_SICK_BACKDATE_DAYS,
    ApprovalFilterForm,
    LeaveFilterForm,
    filter_leave_requests,
    form_class_for,
)
from .models import LeaveRequest, LeaveType

LEAVE_TYPE_OPTIONS = [
    {
        "type": LeaveType.PAID,
        "icon": "bi-sun",
        "title": "Paid leave",
        "text": "Paid vacation days, as a period or a single half day.",
    },
    {
        "type": LeaveType.UNPAID,
        "icon": "bi-calendar-x",
        "title": "Unpaid leave",
        "text": "Time off without pay, as a period or a single half day.",
    },
    {
        "type": LeaveType.SICK,
        "icon": "bi-bandaid",
        "title": "Sick leave",
        "text": (
            "Whole days with a sick note (PDF, JPG or PNG). "
            f"Can start up to {MAX_SICK_BACKDATE_DAYS} days ago."
        ),
    },
]

# Short rules shown under the type switch on the request form.
LEAVE_TYPE_RULES = {
    LeaveType.PAID: [
        ("bi-calendar-check", "Starts today or later"),
        ("bi-circle-half", "Half days allowed"),
    ],
    LeaveType.UNPAID: [
        ("bi-calendar-check", "Starts today or later"),
        ("bi-circle-half", "Half days allowed"),
    ],
    LeaveType.SICK: [
        ("bi-paperclip", "Sick note required"),
        ("bi-clock-history", f"Can start up to {MAX_SICK_BACKDATE_DAYS} days ago"),
        ("bi-calendar-week", "Whole days only"),
    ],
}

STATUS_LABELS = {"": "All", "pending": "Pending", "approved": "Approved"}


def with_people(queryset):
    return queryset.select_related(
        "requester",
        "requester__role",
        "requester__team",
        "requester__team__leader",
        "approved_by",
    )


def reviewer_summary(requester):
    """Who reviews ``requester``'s leave requests, in words."""
    if requester.is_ceo:
        return "a CEO (CEOs may approve their own requests, as nobody ranks above them)"
    team = requester.team
    lead = team.leader if team is not None and team.leader_id not in (None, requester.pk) else None
    if lead is None:
        return "a CEO"
    if lead.is_on_leave():
        return f"a CEO, because team lead {lead} is on leave"
    return f"team lead {lead} or a CEO"


def approval_denied_reason(leave, user):
    if leave.approved:
        return "This request has already been approved."
    if leave.is_reviewer(user) and not user.is_ceo:
        return "You are on leave, so a CEO reviews your team's requests until you are back."
    return "Only a CEO or the requester's team lead can approve or reject this request."


def status_tabs(request, queryset, current, order, all_value):
    """Status tabs (with counts) for a leave list.

    ``all_value`` is the query value of the "All" tab: None drops the
    parameter, "" keeps an explicit empty status.
    """
    pending = queryset.pending().count()
    approved = queryset.approved().count()
    counts = {"pending": pending, "approved": approved, "": pending + approved}
    return [
        {
            "label": STATUS_LABELS[value],
            "count": counts[value],
            "url": url_with_query(request, status=value or all_value, page=None),
            "active": value == current,
        }
        for value in order
    ]


# --- The requester's own requests ---------------------------------------------


class MyLeaveListView(PaginatedListMixin, ListView):
    model = LeaveRequest
    template_name = "leaves/leave_list.html"
    context_object_name = "leave_requests"
    filter_form_class = LeaveFilterForm

    def get_queryset(self):
        return super().get_queryset().filter(requester=self.request.user).select_related("approved_by")

    def filter_queryset(self, queryset, data):
        return filter_leave_requests(queryset, data)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        current = self.request.GET.get("status", "")
        mine = LeaveRequest.objects.filter(requester=self.request.user)
        context.update(
            current_status=current,
            status_tabs=status_tabs(
                self.request, mine, current, order=("", "pending", "approved"), all_value=None
            ),
        )
        return context


class LeaveTypeChoiceView(TemplateView):
    template_name = "leaves/leave_type_choice.html"
    extra_context = {"leave_type_options": LEAVE_TYPE_OPTIONS}


class LeaveFormMixin(SuccessMessageMixin):
    model = LeaveRequest
    template_name = "leaves/leave_form.html"

    def get_leave_type(self):
        raise NotImplementedError

    def get_form_class(self):
        return form_class_for(self.get_leave_type())

    def get_requester(self):
        return self.request.user

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs.update(requester=self.get_requester(), leave_type=self.get_leave_type())
        return kwargs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        leave_type = LeaveType(self.get_leave_type())
        context.update(
            leave_type=leave_type,
            type_rules=LEAVE_TYPE_RULES[leave_type],
            reviewer_summary=reviewer_summary(self.get_requester()),
        )
        return context

    def get_success_url(self):
        return self.object.get_absolute_url()


class LeaveCreateView(LeaveFormMixin, CreateView):
    success_message = "Your request was sent and is waiting for approval."

    def get_leave_type(self):
        try:
            return LeaveType(self.kwargs["leave_type"])
        except ValueError:
            raise Http404("Unknown leave type.") from None

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        current = self.get_leave_type()
        context["type_switch"] = [
            {
                "label": option["title"].replace(" leave", "").capitalize(),
                "icon": option["icon"],
                "url": reverse("leaves:create", args=[option["type"]]),
                "active": option["type"] == current,
            }
            for option in LEAVE_TYPE_OPTIONS
        ]
        return context


class LeaveUpdateView(LeaveFormMixin, UpdateView):
    context_object_name = "leave"
    success_message = "Your request was updated."

    def get_object(self, queryset=None):
        leave = super().get_object(queryset)
        if not leave.can_edit(self.request.user):
            raise PermissionDenied("Only your own requests can be edited, and only before they are approved.")
        return leave

    def get_leave_type(self):
        return self.object.leave_type

    def get_requester(self):
        return self.object.requester


class LeaveDetailView(DetailView):
    model = LeaveRequest
    template_name = "leaves/leave_detail.html"
    context_object_name = "leave"

    def get_queryset(self):
        return with_people(LeaveRequest.objects.all())

    def get_object(self, queryset=None):
        leave = super().get_object(queryset)
        if not leave.can_view(self.request.user):
            raise PermissionDenied("You can only see your own requests and those you review.")
        return leave

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        leave, user = self.object, self.request.user
        context.update(
            can_edit=leave.can_edit(user),
            can_delete=leave.can_delete(user),
            can_approve=leave.can_approve(user),
            is_reviewer=leave.is_reviewer(user),
            reviewer_summary=reviewer_summary(leave.requester),
        )
        return context


class LeaveDeleteView(DeletePageMixin, DeleteView):
    """The requester withdraws a request that has not been approved yet."""

    model = LeaveRequest
    object_label = "leave request"
    success_url = reverse_lazy("leaves:my_list")

    def get_object(self, queryset=None):
        leave = super().get_object(queryset)
        if not leave.can_delete(self.request.user):
            raise PermissionDenied("Only your own requests can be deleted, and only before they are approved.")
        return leave

    def form_valid(self, form):
        messages.success(self.request, "Your leave request was deleted.")
        return super().form_valid(form)


class LeaveAttachmentView(View):
    """Download a sick note. Only the requester and their reviewers may."""

    def get(self, request, pk):
        leave = get_object_or_404(LeaveRequest.objects.select_related("requester__team"), pk=pk)
        if not leave.can_view(request.user):
            raise PermissionDenied("You are not allowed to download this file.")
        if not leave.attachment:
            raise Http404("This request has no attachment.")
        try:
            handle = leave.attachment.open("rb")
        except FileNotFoundError:
            raise Http404("The attached file is missing on the server.") from None
        extension = Path(leave.attachment.name).suffix.lower()
        return FileResponse(handle, as_attachment=True, filename=f"sick-note-{leave.pk}{extension}")


# --- Reviewing requests ---------------------------------------------------------


class ApproverRequiredMixin(UserPassesTestMixin):
    permission_denied_message = "Only CEOs and team leads review leave requests."

    def test_func(self):
        user = self.request.user
        return user.is_authenticated and user.is_approver


class ApprovalListView(ApproverRequiredMixin, PaginatedListMixin, ListView):
    """Requests the signed-in reviewer manages: everyone's (CEO) or their team's (team lead)."""

    model = LeaveRequest
    template_name = "leaves/approval_list.html"
    context_object_name = "leave_requests"
    filter_form_class = ApprovalFilterForm

    def get_filter_data(self):
        # Show the pending queue unless another status is asked for.
        data = self.request.GET.copy()
        data.setdefault("status", "pending")
        return data

    def get_queryset(self):
        queryset = super().get_queryset().managed_by(self.request.user)
        return with_people(queryset).order_by("approved", "start_date", "pk")

    def filter_queryset(self, queryset, data):
        queryset = filter_leave_requests(queryset, data)
        for term in data.get("q", "").split():
            term = term.lower()
            queryset = queryset.filter(
                Q(requester__username__ulower__contains=term)
                | Q(requester__first_name__ulower__contains=term)
                | Q(requester__last_name__ulower__contains=term)
            )
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        viewer_on_leave = user.is_on_leave()
        for leave in context["leave_requests"]:
            leave.viewer_can_approve = leave.can_approve(user, user_on_leave=viewer_on_leave)
        current = self.get_filter_data().get("status", "")
        today = timezone.localdate()
        context.update(
            viewer_on_leave=viewer_on_leave,
            on_leave_ids=set(
                LeaveRequest.objects.on_day(today).values_list("requester_id", flat=True)
            ),
            current_status=current,
            status_tabs=status_tabs(
                self.request,
                LeaveRequest.objects.managed_by(user),
                current,
                order=("pending", "approved", ""),
                all_value="",
            ),
        )
        return context


class LeaveApproveView(View):
    http_method_names = ["post"]

    def post(self, request, pk):
        leave = get_object_or_404(LeaveRequest.objects.select_related("requester__team"), pk=pk)
        if not leave.can_approve(request.user):
            raise PermissionDenied(approval_denied_reason(leave, request.user))
        updated = LeaveRequest.objects.filter(pk=leave.pk, approved=False).update(
            approved=True, approved_by=request.user, approved_at=timezone.now()
        )
        if updated:
            messages.success(
                request,
                f"Approved {leave.requester}'s {leave.get_leave_type_display().lower()} "
                f"({leave.period_display}).",
            )
        return redirect(safe_next_url(request, reverse("leaves:approvals")))


class LeaveRejectView(View):
    """Reject a request. Rejected requests are deleted, as the specification asks."""

    http_method_names = ["post"]

    def post(self, request, pk):
        leave = get_object_or_404(LeaveRequest.objects.select_related("requester__team"), pk=pk)
        if not leave.can_approve(request.user):
            raise PermissionDenied(approval_denied_reason(leave, request.user))
        summary = (
            f"{leave.requester}'s {leave.get_leave_type_display().lower()} ({leave.period_display})"
        )
        leave.delete()
        messages.success(request, f"Rejected and deleted {summary}.")
        return redirect("leaves:approvals")
