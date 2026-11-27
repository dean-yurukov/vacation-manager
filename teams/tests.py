from django.test import TestCase
from django.urls import reverse

from accounts.models import Role
from core.testing import make_user
from projects.models import Project

from .models import Team


class TeamCrudTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.ceo = make_user("boss", role=Role.CEO)
        cls.dev = make_user("dev")
        cls.lead = make_user("lead", role=Role.TEAM_LEAD)
        cls.project = Project.objects.create(name="Portal", description="Customer portal")

    def test_only_a_ceo_creates_teams(self):
        self.client.force_login(self.dev)
        response = self.client.post(reverse("teams:create"), {"name": "Hackers"})
        self.assertEqual(response.status_code, 403)
        self.assertFalse(Team.objects.exists())

    def test_team_lead_becomes_a_member_of_the_team(self):
        self.client.force_login(self.ceo)
        response = self.client.post(reverse("teams:create"), {
            "name": "Phoenix", "project": self.project.pk, "leader": self.lead.pk,
        })
        team = Team.objects.get(name="Phoenix")
        self.assertRedirects(response, team.get_absolute_url())
        self.lead.refresh_from_db()
        self.assertEqual(team.leader, self.lead)
        self.assertEqual(self.lead.team, team)

    def test_only_free_team_leads_can_lead_a_team(self):
        Team.objects.create(name="Orion", leader=self.lead)
        self.client.force_login(self.ceo)
        response = self.client.get(reverse("teams:create"))
        choices = response.context["form"].fields["leader"].queryset
        self.assertNotIn(self.lead, choices)  # already leads Orion
        self.assertNotIn(self.dev, choices)  # not a team lead

    def test_team_names_are_unique_regardless_of_case(self):
        Team.objects.create(name="Phoenix")
        self.client.force_login(self.ceo)
        response = self.client.post(reverse("teams:create"), {"name": "PHOENIX"})
        self.assertFormError(response.context["form"], "name", "A team with this name already exists.")

    def test_deleting_a_team_keeps_its_members(self):
        team = Team.objects.create(name="Phoenix")
        self.dev.team = team
        self.dev.save()
        self.client.force_login(self.ceo)
        self.client.post(reverse("teams:delete", args=[team.pk]))
        self.dev.refresh_from_db()
        self.assertIsNone(self.dev.team)


class TeamMembershipTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.ceo = make_user("boss", role=Role.CEO)
        cls.team = Team.objects.create(name="Phoenix")
        cls.dev = make_user("dev")

    def test_ceo_adds_and_removes_members(self):
        self.client.force_login(self.ceo)
        self.client.post(reverse("teams:add_member", args=[self.team.pk]), {"user": self.dev.pk})
        self.dev.refresh_from_db()
        self.assertEqual(self.dev.team, self.team)

        response = self.client.get(self.team.get_absolute_url())
        self.assertIn(self.dev, response.context["members"])

        self.client.post(reverse("teams:remove_member", args=[self.team.pk, self.dev.pk]))
        self.dev.refresh_from_db()
        self.assertIsNone(self.dev.team)

    def test_removing_the_team_lead_clears_the_leadership(self):
        lead = make_user("lead", role=Role.TEAM_LEAD, team=self.team)
        self.team.leader = lead
        self.team.save()
        self.client.force_login(self.ceo)
        self.client.post(reverse("teams:remove_member", args=[self.team.pk, lead.pk]))
        self.team.refresh_from_db()
        self.assertIsNone(self.team.leader)

    def test_other_users_cannot_change_members(self):
        self.client.force_login(self.dev)
        response = self.client.post(reverse("teams:add_member", args=[self.team.pk]), {"user": self.dev.pk})
        self.assertEqual(response.status_code, 403)
        self.dev.refresh_from_db()
        self.assertIsNone(self.dev.team)

    def test_membership_changes_need_post(self):
        self.client.force_login(self.ceo)
        response = self.client.get(reverse("teams:add_member", args=[self.team.pk]))
        self.assertEqual(response.status_code, 405)


class TeamFilterTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.viewer = make_user("viewer")
        portal = Project.objects.create(name="Customer Portal", description="Web")
        mobile = Project.objects.create(name="Mobile App", description="Phones")
        Team.objects.create(name="Phoenix", project=portal)
        Team.objects.create(name="Orion", project=mobile)
        Team.objects.create(name="Portal Ops")

    def names(self, **params):
        self.client.force_login(self.viewer)
        response = self.client.get(reverse("teams:list"), params)
        return sorted(team.name for team in response.context["teams"])

    def test_filter_by_team_name_or_project_name(self):
        self.assertEqual(self.names(q="portal"), ["Phoenix", "Portal Ops"])
        self.assertEqual(self.names(q="orion"), ["Orion"])
        self.assertEqual(self.names(q="mobile"), ["Orion"])
