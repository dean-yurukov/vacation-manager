from django.contrib import messages
from django.contrib.messages.views import SuccessMessageMixin
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from core.mixins import CEORequiredMixin, DeletePageMixin, FormPageMixin, PaginatedListMixin
from teams.models import Team

from .forms import AddTeamForm, ProjectFilterForm, ProjectForm
from .models import Project


class ProjectListView(PaginatedListMixin, ListView):
    model = Project
    template_name = "projects/project_list.html"
    context_object_name = "projects"
    filter_form_class = ProjectFilterForm

    def get_queryset(self):
        return super().get_queryset().annotate(team_count=Count("teams")).order_by("name")

    def filter_queryset(self, queryset, data):
        for term in data.get("q", "").split():
            term = term.lower()
            queryset = queryset.filter(
                Q(name__ulower__contains=term) | Q(description__ulower__contains=term)
            )
        return queryset


class ProjectDetailView(DetailView):
    model = Project
    template_name = "projects/project_detail.html"
    context_object_name = "project"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["teams"] = (
            self.object.teams.select_related("leader")
            .annotate(member_count=Count("members"))
            .order_by("name")
        )
        if self.request.user.is_ceo:
            context["add_team_form"] = AddTeamForm(project=self.object)
        return context


class ProjectCreateView(CEORequiredMixin, SuccessMessageMixin, FormPageMixin, CreateView):
    model = Project
    form_class = ProjectForm
    template_name = "form_page.html"
    page_title = "New project"
    submit_label = "Create project"
    cancel_url = reverse_lazy("projects:list")
    success_message = "Project %(name)s was created."


class ProjectUpdateView(CEORequiredMixin, SuccessMessageMixin, FormPageMixin, UpdateView):
    model = Project
    form_class = ProjectForm
    template_name = "form_page.html"
    submit_label = "Save changes"
    success_message = "Project %(name)s was updated."

    def get_page_title(self):
        return f"Edit project {self.object}"

    def get_cancel_url(self):
        return self.object.get_absolute_url()


class ProjectDeleteView(CEORequiredMixin, DeletePageMixin, DeleteView):
    model = Project
    object_label = "project"
    success_url = reverse_lazy("projects:list")

    def get_delete_warnings(self):
        count = self.object.teams.count()
        if count:
            return [f"{count} team(s) working on it will be left without a project."]
        return []

    def form_valid(self, form):
        messages.success(self.request, f"Project {self.object} was deleted.")
        return super().form_valid(form)


class ProjectAddTeamView(CEORequiredMixin, View):
    http_method_names = ["post"]

    def post(self, request, pk):
        project = get_object_or_404(Project, pk=pk)
        form = AddTeamForm(request.POST, project=project)
        if form.is_valid():
            team = form.cleaned_data["team"]
            team.project = project
            team.save(update_fields=["project"])
            messages.success(request, f"Team {team} now works on {project}.")
        else:
            messages.error(request, "Choose a team to add to the project.")
        return redirect(project)


class ProjectRemoveTeamView(CEORequiredMixin, View):
    http_method_names = ["post"]

    def post(self, request, pk, team_pk):
        project = get_object_or_404(Project, pk=pk)
        team = get_object_or_404(Team, pk=team_pk, project=project)
        team.project = None
        team.save(update_fields=["project"])
        messages.success(request, f"Team {team} was removed from {project}.")
        return redirect(project)
