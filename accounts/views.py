from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model, login, update_session_auth_hash
from django.contrib.auth import views as auth_views
from django.contrib.auth.decorators import login_not_required
from django.contrib.messages.views import SuccessMessageMixin
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views import View
from django.views.generic import CreateView, DeleteView, DetailView, FormView, ListView, UpdateView

from core.mixins import CEORequiredMixin, DeletePageMixin, FormPageMixin, PaginatedListMixin
from leaves.models import LeaveRequest

from .forms import (
    LoginForm,
    OwnPasswordChangeForm,
    RegistrationForm,
    RoleFilterForm,
    RoleForm,
    UserCreateForm,
    UserFilterForm,
    UserSetPasswordForm,
    UserTeamForm,
    UserUpdateForm,
)
from .models import Role

User = get_user_model()


def users_on_leave_today():
    today = timezone.localdate()
    return set(LeaveRequest.objects.on_day(today).values_list("requester_id", flat=True))


# --- Authentication -----------------------------------------------------------


class LoginView(auth_views.LoginView):
    template_name = "accounts/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True


@method_decorator(login_not_required, name="dispatch")
class RegisterView(CreateView):
    form_class = RegistrationForm
    template_name = "accounts/register.html"

    def dispatch(self, request, *args, **kwargs):
        if not settings.VACATION_ALLOW_SIGNUP:
            raise Http404("Sign-up is disabled.")
        if request.user.is_authenticated:
            return redirect("core:dashboard")
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        user = form.save()
        login(self.request, user)
        messages.success(
            self.request,
            "Welcome! Your account is ready. A CEO will assign your role and team.",
        )
        return redirect("core:dashboard")


class PasswordChangeView(SuccessMessageMixin, FormPageMixin, auth_views.PasswordChangeView):
    form_class = OwnPasswordChangeForm
    template_name = "form_page.html"
    page_title = "Change your password"
    submit_label = "Change password"
    cancel_url = reverse_lazy("core:dashboard")
    success_url = reverse_lazy("core:dashboard")
    success_message = "Your password was changed."


# --- Users --------------------------------------------------------------------


class UserListView(PaginatedListMixin, ListView):
    model = User
    template_name = "accounts/user_list.html"
    context_object_name = "people"
    filter_form_class = UserFilterForm

    def get_queryset(self):
        return super().get_queryset().select_related("role", "team")

    def filter_queryset(self, queryset, data):
        # Every word must match the username, first name, last name or role.
        for term in data.get("q", "").split():
            term = term.lower()
            queryset = queryset.filter(
                Q(username__ulower__contains=term)
                | Q(first_name__ulower__contains=term)
                | Q(last_name__ulower__contains=term)
                | Q(role__name__ulower__contains=term)
            )
        if data.get("role"):
            queryset = queryset.filter(role=data["role"])
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["on_leave_ids"] = users_on_leave_today()
        return context


class UserDetailView(DetailView):
    model = User
    template_name = "accounts/user_detail.html"
    # Not "user": that name already holds the signed-in user in every template.
    context_object_name = "person"

    def get_queryset(self):
        return User.objects.select_related("role", "team", "team__project", "team__leader")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        person = self.object
        viewer = self.request.user
        context["led_team"] = person.led_team_or_none
        context["is_on_leave"] = person.is_on_leave()
        if viewer.is_ceo:
            context["team_form"] = UserTeamForm(instance=person)
        # Leave history is private: the person, a CEO, or the person's team lead.
        leads_person = person.team is not None and person.team.leader_id == viewer.pk
        if viewer.pk == person.pk or viewer.is_ceo or leads_person:
            context["show_requests"] = True
            context["recent_requests"] = person.leave_requests.all()[:5]
        return context


class UserCreateView(CEORequiredMixin, SuccessMessageMixin, FormPageMixin, CreateView):
    model = User
    form_class = UserCreateForm
    template_name = "form_page.html"
    page_title = "New user"
    submit_label = "Create user"
    cancel_url = reverse_lazy("accounts:user_list")
    success_message = "User %(username)s was created."

    def get_success_url(self):
        return self.object.get_absolute_url()


class UserUpdateView(CEORequiredMixin, SuccessMessageMixin, FormPageMixin, UpdateView):
    model = User
    form_class = UserUpdateForm
    template_name = "form_page.html"
    context_object_name = "person"
    submit_label = "Save changes"
    success_message = "User %(username)s was updated."

    def get_page_title(self):
        return f"Edit {self.object}"

    def get_cancel_url(self):
        return self.object.get_absolute_url()

    def get_success_url(self):
        return self.object.get_absolute_url()


class UserDeleteView(CEORequiredMixin, DeletePageMixin, DeleteView):
    model = User
    context_object_name = "person"
    object_label = "user"
    success_url = reverse_lazy("accounts:user_list")

    def get_object(self, queryset=None):
        person = super().get_object(queryset)
        if person.pk == self.request.user.pk:
            raise PermissionDenied("You cannot delete your own account.")
        return person

    def get_delete_warnings(self):
        warnings = []
        count = self.object.leave_requests.count()
        if count:
            warnings.append(f"Their {count} leave request(s) will be deleted too.")
        if self.object.led_team_or_none:
            warnings.append(f"Team {self.object.led_team} will be left without a team lead.")
        return warnings

    def form_valid(self, form):
        messages.success(self.request, f"User {self.object.username} was deleted.")
        return super().form_valid(form)


class UserSetTeamView(CEORequiredMixin, View):
    """Set a user's team from their detail page."""

    http_method_names = ["post"]

    def post(self, request, pk):
        person = get_object_or_404(User, pk=pk)
        form = UserTeamForm(request.POST, instance=person)
        if form.is_valid():
            form.save()
            if person.team:
                messages.success(request, f"{person} is now a member of {person.team}.")
            else:
                messages.success(request, f"{person} is no longer in a team.")
        else:
            messages.error(request, "Choose a valid team.")
        return redirect(person)


class UserSetPasswordView(CEORequiredMixin, FormPageMixin, FormView):
    form_class = UserSetPasswordForm
    template_name = "form_page.html"
    submit_label = "Set password"

    def get_person(self):
        if not hasattr(self, "_person"):
            self._person = get_object_or_404(User, pk=self.kwargs["pk"])
        return self._person

    def get_page_title(self):
        return f"Set a new password for {self.get_person()}"

    def get_cancel_url(self):
        return self.get_person().get_absolute_url()

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.get_person()
        return kwargs

    def form_valid(self, form):
        person = form.save()
        if person.pk == self.request.user.pk:
            update_session_auth_hash(self.request, person)
        messages.success(self.request, f"The password of {person.username} was changed.")
        return redirect(person)


# --- Roles --------------------------------------------------------------------


class RoleListView(PaginatedListMixin, ListView):
    model = Role
    template_name = "accounts/role_list.html"
    context_object_name = "roles"
    filter_form_class = RoleFilterForm

    def get_queryset(self):
        # Meta.ordering is ignored in GROUP BY queries, so order explicitly.
        return super().get_queryset().annotate(user_count=Count("users")).order_by("name")

    def filter_queryset(self, queryset, data):
        term = data.get("q", "").strip().lower()
        if term:
            queryset = queryset.filter(name__ulower__contains=term)
        return queryset


class RoleDetailView(PaginatedListMixin, ListView):
    """A role and every user who has it (paginated)."""

    template_name = "accounts/role_detail.html"
    context_object_name = "people"

    def get_role(self):
        if not hasattr(self, "_role"):
            self._role = get_object_or_404(Role, pk=self.kwargs["pk"])
        return self._role

    def get_queryset(self):
        return self.get_role().users.select_related("team").order_by("first_name", "last_name")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["role"] = self.get_role()
        context["on_leave_ids"] = users_on_leave_today()
        return context


class SystemRoleProtectionMixin:
    def get_object(self, queryset=None):
        role = super().get_object(queryset)
        if role.is_system:
            raise PermissionDenied(
                f"“{role}” is a built-in role. The system depends on it, so it cannot be "
                "renamed or deleted."
            )
        return role


class RoleCreateView(CEORequiredMixin, SuccessMessageMixin, FormPageMixin, CreateView):
    model = Role
    form_class = RoleForm
    template_name = "form_page.html"
    page_title = "New role"
    submit_label = "Create role"
    cancel_url = reverse_lazy("accounts:role_list")
    success_message = "Role %(name)s was created."


class RoleUpdateView(
    CEORequiredMixin, SystemRoleProtectionMixin, SuccessMessageMixin, FormPageMixin, UpdateView
):
    model = Role
    form_class = RoleForm
    template_name = "form_page.html"
    submit_label = "Save changes"
    success_message = "Role %(name)s was updated."

    def get_page_title(self):
        return f"Edit role {self.object}"

    def get_cancel_url(self):
        return self.object.get_absolute_url()


class RoleDeleteView(CEORequiredMixin, SystemRoleProtectionMixin, DeletePageMixin, DeleteView):
    model = Role
    object_label = "role"
    success_url = reverse_lazy("accounts:role_list")

    def get_delete_warnings(self):
        count = self.object.users.count()
        if count:
            return [f"{count} user(s) with this role will be moved to “{Role.UNASSIGNED}”."]
        return []

    def form_valid(self, form):
        messages.success(self.request, f"Role {self.object} was deleted.")
        return super().form_valid(form)
