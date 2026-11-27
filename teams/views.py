from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.messages.views import SuccessMessageMixin
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.utils import timezone
from django.views import View
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from core.mixins import CEORequiredMixin, DeletePageMixin, FormPageMixin, PaginatedListMixin
from leaves.models import LeaveRequest

from .forms import AddMemberForm, TeamFilterForm, TeamForm
from .models import Team

User = get_user_model()


class TeamListView(PaginatedListMixin, ListView):
    model = Team
    template_name = "teams/team_list.html"
    context_object_name = "teams"
    filter_form_class = TeamFilterForm

    def get_queryset(self):
        return (
            super()
            .get_queryset()
            .select_related("project", "leader")
            .annotate(member_count=Count("members"))
            .order_by("name")
        )

    def filter_queryset(self, queryset, data):
        for term in data.get("q", "").split():
            term = term.lower()
            queryset = queryset.filter(
                Q(name__ulower__contains=term) | Q(project__name__ulower__contains=term)
            )
        if data.get("project"):
            queryset = queryset.filter(project=data["project"])
        return queryset


class TeamDetailView(DetailView):
    model = Team
    template_name = "teams/team_detail.html"
    context_object_name = "team"

    def get_queryset(self):
        return Team.objects.select_related("project", "leader", "leader__role")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        team = self.object
        members = team.members.select_related("role").order_by("first_name", "last_name")
        context["members"] = members
        context["on_leave_ids"] = set(
            LeaveRequest.objects.on_day(timezone.localdate())
            .filter(Q(requester__team=team) | Q(requester=team.leader_id))
            .values_list("requester_id", flat=True)
        )
        if self.request.user.is_ceo:
            context["add_member_form"] = AddMemberForm(team=team)
        return context


class TeamCreateView(CEORequiredMixin, SuccessMessageMixin, FormPageMixin, CreateView):
    model = Team
    form_class = TeamForm
    template_name = "form_page.html"
    page_title = "New team"
    submit_label = "Create team"
    cancel_url = reverse_lazy("teams:list")
    success_message = "Team %(name)s was created."


class TeamUpdateView(CEORequiredMixin, SuccessMessageMixin, FormPageMixin, UpdateView):
    model = Team
    form_class = TeamForm
    template_name = "form_page.html"
    submit_label = "Save changes"
    success_message = "Team %(name)s was updated."

    def get_page_title(self):
        return f"Edit team {self.object}"

    def get_cancel_url(self):
        return self.object.get_absolute_url()


class TeamDeleteView(CEORequiredMixin, DeletePageMixin, DeleteView):
    model = Team
    object_label = "team"
    success_url = reverse_lazy("teams:list")

    def get_delete_warnings(self):
        count = self.object.members.count()
        if count:
            return [f"Its {count} member(s) will be left without a team."]
        return []

    def form_valid(self, form):
        messages.success(self.request, f"Team {self.object} was deleted.")
        return super().form_valid(form)


class TeamAddMemberView(CEORequiredMixin, View):
    http_method_names = ["post"]

    def post(self, request, pk):
        team = get_object_or_404(Team, pk=pk)
        form = AddMemberForm(request.POST, team=team)
        if form.is_valid():
            person = form.cleaned_data["user"]
            person.team = team
            person.save(update_fields=["team"])
            messages.success(request, f"{person} joined {team}.")
        else:
            messages.error(request, "Choose a person to add to the team.")
        return redirect(team)


class TeamRemoveMemberView(CEORequiredMixin, View):
    http_method_names = ["post"]

    def post(self, request, pk, user_pk):
        team = get_object_or_404(Team, pk=pk)
        person = get_object_or_404(User, pk=user_pk, team=team)
        was_lead = team.leader_id == person.pk
        person.team = None
        person.save(update_fields=["team"])
        message = f"{person} was removed from {team}."
        if was_lead:
            message += " The team no longer has a team lead."
        messages.success(request, message)
        return redirect(team)
