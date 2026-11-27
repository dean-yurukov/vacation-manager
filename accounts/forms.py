from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import (
    AuthenticationForm,
    PasswordChangeForm,
    SetPasswordForm,
    UserCreationForm,
    UsernameField,
)
from django.core.exceptions import ValidationError

from core.forms import BootstrapFormMixin, SearchInput
from core.validators import validate_unique_ci

from .models import Role

User = get_user_model()

USER_FIELDS = ("username", "first_name", "last_name", "role", "team")


def person_label(user):
    return f"{user.get_full_name()} ({user.username})"


class UniqueUsernameMixin:
    """Usernames are unique regardless of letter case ("Ivan" = "ivan")."""

    def clean_username(self):
        username = self.cleaned_data.get("username")
        validate_unique_ci(
            User, "username", username, self.instance, "A user with that username already exists."
        )
        return username


class OrganizationFieldsMixin:
    """Labels and defaults for the role and team fields."""

    def setup_organization_fields(self):
        role_field = self.fields["role"]
        role_field.empty_label = None
        role_field.help_text = (
            "Changing a team lead's role also removes them as the lead of their team."
        )
        if not self.instance.pk and not self.is_bound:
            role_field.initial = Role.objects.filter(name=Role.UNASSIGNED).first()
        self.fields["team"].empty_label = "No team"


class LoginForm(BootstrapFormMixin, AuthenticationForm):
    pass


class RegistrationForm(UniqueUsernameMixin, BootstrapFormMixin, UserCreationForm):
    """Self sign-up. New accounts get the "Unassigned" role and no team."""

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "first_name", "last_name")


class UserCreateForm(UniqueUsernameMixin, OrganizationFieldsMixin, BootstrapFormMixin, UserCreationForm):
    """A CEO creates an account with a role, a team and a first password."""

    class Meta(UserCreationForm.Meta):
        model = User
        fields = USER_FIELDS

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.setup_organization_fields()


class UserUpdateForm(UniqueUsernameMixin, OrganizationFieldsMixin, BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = User
        fields = USER_FIELDS
        field_classes = {"username": UsernameField}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._was_ceo = self.instance.pk is not None and self.instance.is_ceo
        self.setup_organization_fields()

    def clean_role(self):
        role = self.cleaned_data.get("role")
        if self._was_ceo and role is not None and role.name != Role.CEO:
            other_ceos = User.objects.filter(role__name=Role.CEO).exclude(pk=self.instance.pk)
            if not other_ceos.exists():
                raise ValidationError(
                    "This is the only CEO. Give another user the CEO role first."
                )
        return role


class UserTeamForm(BootstrapFormMixin, forms.ModelForm):
    """The "team" selector on a user's detail page."""

    class Meta:
        model = User
        fields = ("team",)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["team"].empty_label = "No team"


class UserSetPasswordForm(BootstrapFormMixin, SetPasswordForm):
    pass


class OwnPasswordChangeForm(BootstrapFormMixin, PasswordChangeForm):
    pass


class RoleForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Role
        fields = ("name",)

    def clean_name(self):
        name = self.cleaned_data.get("name")
        validate_unique_ci(Role, "name", name, self.instance, "A role with this name already exists.")
        return name


class UserFilterForm(BootstrapFormMixin, forms.Form):
    q = forms.CharField(
        label="Search",
        required=False,
        max_length=100,
        widget=SearchInput(attrs={"placeholder": "Username, first name, last name or role"}),
    )
    role = forms.ModelChoiceField(
        label="Role", queryset=Role.objects.all(), required=False, empty_label="All roles"
    )


class RoleFilterForm(BootstrapFormMixin, forms.Form):
    q = forms.CharField(
        label="Search",
        required=False,
        max_length=50,
        widget=SearchInput(attrs={"placeholder": "Role name"}),
    )
