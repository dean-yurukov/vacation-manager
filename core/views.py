from django.contrib.auth import get_user_model
from django.utils import timezone
from django.views.generic import TemplateView

from accounts.models import Role
from leaves.models import LeaveRequest
from projects.models import Project
from teams.models import Team

User = get_user_model()


def greeting_for(hour):
    if hour < 12:
        return "Good morning"
    if hour < 18:
        return "Good afternoon"
    return "Good evening"


class DashboardView(TemplateView):
    template_name = "core/dashboard.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        now = timezone.localtime()
        today = now.date()
        mine = LeaveRequest.objects.filter(requester=user)
        away_today = list(
            LeaveRequest.objects.on_day(today)
            .select_related("requester", "requester__team")
            .order_by("requester__first_name", "requester__last_name")
        )
        i_am_on_leave = any(leave.requester_id == user.pk for leave in away_today)

        context.update(
            today=today,
            greeting=greeting_for(now.hour),
            my_pending_count=mine.pending().count(),
            my_upcoming=list(mine.approved().filter(end_date__gte=today).order_by("start_date")[:4]),
            my_recent=list(mine.select_related("approved_by")[:5]),
            i_am_on_leave=i_am_on_leave,
            away_today=away_today,
            led_team=user.led_team_or_none,
        )
        if user.is_approver:
            queue = LeaveRequest.objects.managed_by(user).pending()
            approval_queue = list(
                queue.select_related("requester", "requester__team").order_by("start_date", "pk")[:5]
            )
            for leave in approval_queue:
                leave.viewer_can_approve = leave.can_approve(user, user_on_leave=i_am_on_leave)
            context.update(approval_queue=approval_queue, approval_count=queue.count())
        if user.is_ceo:
            context["org_counts"] = {
                "people": User.objects.count(),
                "roles": Role.objects.count(),
                "teams": Team.objects.count(),
                "projects": Project.objects.count(),
            }
        return context
