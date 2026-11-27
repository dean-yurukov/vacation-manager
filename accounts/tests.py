from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from core.testing import TEST_PASSWORD, make_user
from teams.models import Team

from .models import Role

User = get_user_model()


class RoleModelTests(TestCase):
    def test_the_four_built_in_roles_exist(self):
        self.assertEqual(
            set(Role.objects.values_list("name", flat=True)),
            {"CEO", "Team Lead", "Developer", "Unassigned"},
        )

    def test_users_without_a_role_get_unassigned(self):
        user = User.objects.create_user(username="plain", password=TEST_PASSWORD, first_name="A", last_name="B")
        self.assertEqual(user.role.name, Role.UNASSIGNED)

    def test_superusers_get_the_ceo_role(self):
        admin = User.objects.create_superuser("root", password=TEST_PASSWORD, first_name="R", last_name="T")
        self.assertTrue(admin.is_ceo)


class RegistrationTests(TestCase):
    def test_sign_up_creates_an_unassigned_user_without_team_and_logs_in(self):
        response = self.client.post(reverse("accounts:register"), {
            "username": "new.person",
            "first_name": "Нова",
            "last_name": "Колежка",
            "password1": "A-very-long-pass-77",
            "password2": "A-very-long-pass-77",
        })
        self.assertRedirects(response, reverse("core:dashboard"))
        user = User.objects.get(username="new.person")
        self.assertTrue(user.is_unassigned)
        self.assertIsNone(user.team)
        self.assertEqual(int(self.client.session["_auth_user_id"]), user.pk)

    def test_usernames_are_unique_regardless_of_case(self):
        make_user("ivan")
        response = self.client.post(reverse("accounts:register"), {
            "username": "IVAN", "first_name": "Ivan", "last_name": "Other",
            "password1": "A-very-long-pass-77", "password2": "A-very-long-pass-77",
        })
        self.assertFormError(response.context["form"], "username", "A user with that username already exists.")


class UserCrudPermissionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.ceo = make_user("boss", role=Role.CEO)
        cls.dev = make_user("dev")
        cls.team = Team.objects.create(name="Phoenix")

    def user_data(self, **overrides):
        data = {
            "username": "fresh",
            "first_name": "Fresh",
            "last_name": "Hire",
            "role": Role.objects.get(name=Role.DEVELOPER).pk,
            "team": self.team.pk,
            "password1": "A-very-long-pass-77",
            "password2": "A-very-long-pass-77",
        }
        data.update(overrides)
        return data

    def test_only_a_ceo_can_create_edit_or_delete_users(self):
        self.client.force_login(self.dev)
        self.assertEqual(self.client.get(reverse("accounts:user_create")).status_code, 403)
        self.assertEqual(self.client.post(reverse("accounts:user_create"), self.user_data()).status_code, 403)
        self.assertEqual(self.client.get(reverse("accounts:user_update", args=[self.ceo.pk])).status_code, 403)
        self.assertEqual(self.client.post(reverse("accounts:user_delete", args=[self.ceo.pk])).status_code, 403)
        self.assertFalse(User.objects.filter(username="fresh").exists())

    def test_everyone_can_browse_people(self):
        self.client.force_login(self.dev)
        self.assertEqual(self.client.get(reverse("accounts:user_list")).status_code, 200)
        self.assertEqual(self.client.get(reverse("accounts:user_detail", args=[self.ceo.pk])).status_code, 200)

    def test_ceo_creates_a_user_with_role_and_team(self):
        self.client.force_login(self.ceo)
        response = self.client.post(reverse("accounts:user_create"), self.user_data())
        user = User.objects.get(username="fresh")
        self.assertRedirects(response, user.get_absolute_url())
        self.assertEqual(user.role.name, Role.DEVELOPER)
        self.assertEqual(user.team, self.team)
        self.assertTrue(user.check_password("A-very-long-pass-77"))

    def test_forms_reject_blank_long_and_invalid_values(self):
        self.client.force_login(self.ceo)
        response = self.client.post(reverse("accounts:user_create"), self.user_data(
            username="x" * 31, first_name="   ", last_name="R2D2",
        ))
        form = response.context["form"]
        self.assertIn("username", form.errors)
        self.assertEqual(form.errors["first_name"], ["This field is required."])
        self.assertIn("last_name", form.errors)
        self.assertFalse(User.objects.filter(last_name="R2D2").exists())

    def test_ceo_sets_the_team_from_the_detail_page(self):
        self.client.force_login(self.ceo)
        response = self.client.post(reverse("accounts:user_set_team", args=[self.dev.pk]), {"team": self.team.pk})
        self.assertRedirects(response, self.dev.get_absolute_url())
        self.dev.refresh_from_db()
        self.assertEqual(self.dev.team, self.team)

    def test_ceo_cannot_delete_their_own_account(self):
        self.client.force_login(self.ceo)
        response = self.client.post(reverse("accounts:user_delete", args=[self.ceo.pk]))
        self.assertEqual(response.status_code, 403)
        self.assertTrue(User.objects.filter(pk=self.ceo.pk).exists())

    def test_the_only_ceo_cannot_lose_the_ceo_role(self):
        self.client.force_login(self.ceo)
        response = self.client.post(reverse("accounts:user_update", args=[self.ceo.pk]), {
            "username": "boss", "first_name": "Boss", "last_name": "Tester",
            "role": Role.objects.get(name=Role.DEVELOPER).pk, "team": "",
        })
        self.assertFormError(response.context["form"], "role", "This is the only CEO. Give another user the CEO role first.")


class UserFilterTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.ceo = make_user("boss", role=Role.CEO, first_name="Elena", last_name="Petrova")
        make_user("ivan.g", role=Role.TEAM_LEAD, first_name="Ivan", last_name="Georgiev")
        make_user("maria", first_name="Maria", last_name="Ivanova")

    def search(self, **params):
        self.client.force_login(self.ceo)
        response = self.client.get(reverse("accounts:user_list"), params)
        return sorted(person.username for person in response.context["people"])

    def test_search_matches_username_first_name_last_name_and_role(self):
        self.assertEqual(self.search(q="ivan"), ["ivan.g", "maria"])  # first name / last name
        self.assertEqual(self.search(q="petrova"), ["boss"])
        self.assertEqual(self.search(q="team lead"), ["ivan.g"])

    def test_filter_by_role(self):
        role = Role.objects.get(name=Role.DEVELOPER)
        self.assertEqual(self.search(role=role.pk), ["maria"])


class RoleCrudTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.ceo = make_user("boss", role=Role.CEO)
        cls.dev = make_user("dev")

    def test_role_list_counts_users(self):
        self.client.force_login(self.dev)
        response = self.client.get(reverse("accounts:role_list"))
        counts = {role.name: role.user_count for role in response.context["roles"]}
        self.assertEqual(counts["CEO"], 1)
        self.assertEqual(counts["Developer"], 1)
        self.assertEqual(counts["Team Lead"], 0)

    def test_role_detail_lists_its_users(self):
        self.client.force_login(self.dev)
        role = Role.objects.get(name=Role.CEO)
        response = self.client.get(reverse("accounts:role_detail", args=[role.pk]))
        self.assertEqual(list(response.context["people"]), [self.ceo])

    def test_ceo_creates_renames_and_deletes_a_custom_role(self):
        self.client.force_login(self.ceo)
        self.client.post(reverse("accounts:role_create"), {"name": "QA Engineer"})
        role = Role.objects.get(name="QA Engineer")
        self.client.post(reverse("accounts:role_update", args=[role.pk]), {"name": "QA"})
        role.refresh_from_db()
        self.assertEqual(role.name, "QA")

        tester = make_user("tester", role="QA")
        self.client.post(reverse("accounts:role_delete", args=[role.pk]))
        self.assertFalse(Role.objects.filter(pk=role.pk).exists())
        tester.refresh_from_db()
        self.assertEqual(tester.role.name, Role.UNASSIGNED)

    def test_role_names_are_unique_regardless_of_case(self):
        self.client.force_login(self.ceo)
        response = self.client.post(reverse("accounts:role_create"), {"name": "developer"})
        self.assertFormError(response.context["form"], "name", "A role with this name already exists.")

    def test_built_in_roles_cannot_be_renamed_or_deleted(self):
        self.client.force_login(self.ceo)
        role = Role.objects.get(name=Role.DEVELOPER)
        self.assertEqual(self.client.post(reverse("accounts:role_update", args=[role.pk]), {"name": "Dev"}).status_code, 403)
        self.assertEqual(self.client.post(reverse("accounts:role_delete", args=[role.pk])).status_code, 403)
        self.assertTrue(Role.objects.filter(name=Role.DEVELOPER).exists())

    def test_only_a_ceo_manages_roles(self):
        self.client.force_login(self.dev)
        self.assertEqual(self.client.post(reverse("accounts:role_create"), {"name": "Hacker"}).status_code, 403)
        self.assertFalse(Role.objects.filter(name="Hacker").exists())


class TeamLeadershipConsistencyTests(TestCase):
    def test_changing_a_team_leads_role_removes_the_leadership(self):
        team = Team.objects.create(name="Atlas")
        lead = make_user("lead", role=Role.TEAM_LEAD, team=team)
        team.leader = lead
        team.save()

        lead.role = Role.objects.get(name=Role.DEVELOPER)
        lead.save()
        team.refresh_from_db()
        self.assertIsNone(team.leader)

    def test_moving_a_team_lead_to_another_team_removes_the_leadership(self):
        atlas = Team.objects.create(name="Atlas")
        orion = Team.objects.create(name="Orion")
        lead = make_user("lead", role=Role.TEAM_LEAD, team=atlas)
        atlas.leader = lead
        atlas.save()

        lead.team = orion
        lead.save(update_fields=["team"])
        atlas.refresh_from_db()
        self.assertIsNone(atlas.leader)
