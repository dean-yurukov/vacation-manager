from django import forms
from django.contrib.auth import get_user_model
from django.db.models import Q

from accounts.forms import person_label
from accounts.models import Role
from core.forms import BootstrapFormMixin, SearchInput
from core.validators import validate_unique_ci
from projects.models import Project

from .models import Team

User = get_user_model()


class TeamForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Team
        fields = ("name", "project", "leader")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["project"].empty_label = "No project yet"

        # Only team leads who do not already lead another team.
        leaders = User.objects.filter(role__name=Role.TEAM_LEAD)
        free = Q(led_team__isnull=True)
        if self.instance.pk:
            free |= Q(led_team=self.instance.pk)
        leader_field = self.fields["leader"]
        leader_field.queryset = leaders.filter(free).order_by("first_name", "last_name")
        leader_field.empty_label = "No team lead"
        leader_field.label_from_instance = person_label
        leader_field.help_text = (
            "Users with the Team Lead role who do not lead another team. "
            "The team lead also becomes a member of this team."
        )

    def clean_name(self):
        name = self.cleaned_data.get("name")
        validate_unique_ci(Team, "name", name, self.instance, "A team with this name already exists.")
        return name

    def save(self, commit=True):
        team = super().save(commit=commit)
        if commit and team.leader_id and team.leader.team_id != team.pk:
            leader = team.leader
            leader.team = team
            leader.save(update_fields=["team"])
        return team


class AddMemberForm(BootstrapFormMixin, forms.Form):
    user = forms.ModelChoiceField(
        label="Add a member",
        queryset=User.objects.none(),
        empty_label="Choose a person",
    )

    def __init__(self, *args, team, **kwargs):
        super().__init__(*args, **kwargs)
        # People who lead another team must be released as lead before they move.
        candidates = (
            User.objects.exclude(team=team)
            .filter(led_team__isnull=True)
            .select_related("team")
            .order_by("first_name", "last_name")
        )
        field = self.fields["user"]
        field.queryset = candidates
        field.label_from_instance = lambda user: (
            f"{person_label(user)}, currently in {user.team}" if user.team else person_label(user)
        )


class TeamFilterForm(BootstrapFormMixin, forms.Form):
    q = forms.CharField(
        label="Search",
        required=False,
        max_length=100,
        widget=SearchInput(attrs={"placeholder": "Team name or project name"}),
    )
    project = forms.ModelChoiceField(
        label="Project",
        queryset=Project.objects.all(),
        required=False,
        empty_label="All projects",
    )
