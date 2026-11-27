from django.test import TestCase
from django.urls import reverse

from accounts.models import Role
from core.testing import make_user
from teams.models import Team

from .models import Project


class ProjectCrudTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.ceo = make_user("boss", role=Role.CEO)
        cls.dev = make_user("dev")

    def test_ceo_creates_edits_and_deletes_a_project(self):
        self.client.force_login(self.ceo)
        self.client.post(reverse("projects:create"), {"name": "Portal", "description": "Customer portal"})
        project = Project.objects.get(name="Portal")
        self.client.post(reverse("projects:update", args=[project.pk]), {"name": "Portal 2", "description": "New"})
        project.refresh_from_db()
        self.assertEqual((project.name, project.description), ("Portal 2", "New"))
        self.client.post(reverse("projects:delete", args=[project.pk]))
        self.assertFalse(Project.objects.exists())

    def test_others_can_view_but_not_change_projects(self):
        project = Project.objects.create(name="Portal", description="Customer portal")
        self.client.force_login(self.dev)
        self.assertEqual(self.client.get(project.get_absolute_url()).status_code, 200)
        self.assertEqual(self.client.post(reverse("projects:delete", args=[project.pk])).status_code, 403)
        self.assertTrue(Project.objects.filter(pk=project.pk).exists())

    def test_validation_rejects_blank_and_too_long_values(self):
        self.client.force_login(self.ceo)
        response = self.client.post(reverse("projects:create"), {"name": " ", "description": "x" * 2001})
        form = response.context["form"]
        self.assertEqual(form.errors["name"], ["This field is required."])
        self.assertIn("description", form.errors)
        self.assertFalse(Project.objects.exists())


class ProjectTeamsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.ceo = make_user("boss", role=Role.CEO)
        cls.project = Project.objects.create(name="Portal", description="Customer portal")
        cls.team = Team.objects.create(name="Phoenix")

    def test_ceo_adds_and_removes_a_team(self):
        self.client.force_login(self.ceo)
        self.client.post(reverse("projects:add_team", args=[self.project.pk]), {"team": self.team.pk})
        self.team.refresh_from_db()
        self.assertEqual(self.team.project, self.project)

        response = self.client.get(self.project.get_absolute_url())
        self.assertIn(self.team, list(response.context["teams"]))

        self.client.post(reverse("projects:remove_team", args=[self.project.pk, self.team.pk]))
        self.team.refresh_from_db()
        self.assertIsNone(self.team.project)


class ProjectFilterTests(TestCase):
    def test_filter_by_name_or_description(self):
        viewer = make_user("viewer")
        Project.objects.create(name="Customer Portal", description="Self-service web site")
        Project.objects.create(name="Data Platform", description="Warehouse and reports")
        self.client.force_login(viewer)
        for term, expected in [("portal", ["Customer Portal"]), ("warehouse", ["Data Platform"])]:
            with self.subTest(term=term):
                response = self.client.get(reverse("projects:list"), {"q": term})
                self.assertEqual([p.name for p in response.context["projects"]], expected)
