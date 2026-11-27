from django import forms

from core.forms import BootstrapFormMixin, SearchInput
from core.validators import validate_unique_ci
from teams.models import Team

from .models import Project


class ProjectForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Project
        fields = ("name", "description")
        widgets = {"description": forms.Textarea(attrs={"rows": 5})}
        help_texts = {"description": "Up to 2000 characters."}

    def clean_name(self):
        name = self.cleaned_data.get("name")
        validate_unique_ci(
            Project, "name", name, self.instance, "A project with this name already exists."
        )
        return name


class AddTeamForm(BootstrapFormMixin, forms.Form):
    team = forms.ModelChoiceField(
        label="Add a team",
        queryset=Team.objects.none(),
        empty_label="Choose a team",
    )

    def __init__(self, *args, project, **kwargs):
        super().__init__(*args, **kwargs)
        field = self.fields["team"]
        field.queryset = Team.objects.exclude(project=project).select_related("project")
        field.label_from_instance = lambda team: (
            f"{team}, currently on {team.project}" if team.project else str(team)
        )


class ProjectFilterForm(BootstrapFormMixin, forms.Form):
    q = forms.CharField(
        label="Search",
        required=False,
        max_length=100,
        widget=SearchInput(attrs={"placeholder": "Project name or description"}),
    )
