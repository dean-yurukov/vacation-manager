from django.conf import settings


def navigation(request):
    """Values the navigation bar needs on every page."""
    context = {"signup_enabled": settings.VACATION_ALLOW_SIGNUP}
    user = getattr(request, "user", None)
    if user is not None and user.is_authenticated and user.is_approver:
        from leaves.models import LeaveRequest

        context["nav_pending_approvals"] = LeaveRequest.objects.managed_by(user).pending().count()
    return context
