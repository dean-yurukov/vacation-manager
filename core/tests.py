import io
from datetime import timedelta

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import Role
from leaves.models import LeaveRequest, LeaveType
from projects.models import Project
from teams.models import Team

from .testing import MediaTestCase, make_user


class LoginRequiredTests(TestCase):
    def test_anonymous_visitors_are_sent_to_the_login_page(self):
        for url in ["/", "/users/", "/roles/", "/teams/", "/projects/", "/leaves/", "/leaves/approvals/"]:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertRedirects(response, f"{reverse('accounts:login')}?next={url}")

    def test_login_and_signup_pages_are_public(self):
        self.assertEqual(self.client.get(reverse("accounts:login")).status_code, 200)
        self.assertEqual(self.client.get(reverse("accounts:register")).status_code, 200)


class DashboardTests(TestCase):
    def test_dashboard_renders_for_every_role(self):
        for index, role in enumerate(Role.SYSTEM_ROLES):
            with self.subTest(role=role):
                self.client.force_login(make_user(f"person{index}", role=role))
                response = self.client.get(reverse("core:dashboard"))
                self.assertEqual(response.status_code, 200)

    def test_unassigned_users_see_a_notice(self):
        self.client.force_login(make_user("newbie", role=Role.UNASSIGNED))
        response = self.client.get(reverse("core:dashboard"))
        self.assertContains(response, "does not have a role yet")


class PaginationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.ceo = make_user("boss", role=Role.CEO)
        for number in range(30):
            make_user(f"dev{number:02d}")

    def setUp(self):
        self.client.force_login(self.ceo)

    def page(self, **params):
        return self.client.get(reverse("accounts:user_list"), params)

    def test_default_page_size_is_ten(self):
        response = self.page()
        self.assertEqual(len(response.context["people"]), 10)
        self.assertEqual(response.context["page_obj"].paginator.num_pages, 4)

    def test_page_size_can_be_25_or_50(self):
        self.assertEqual(len(self.page(page_size=25).context["people"]), 25)
        self.assertEqual(len(self.page(page_size=50).context["people"]), 31)

    def test_other_page_sizes_fall_back_to_ten(self):
        for value in ["7", "1000", "abc", "-5"]:
            with self.subTest(page_size=value):
                self.assertEqual(len(self.page(page_size=value).context["people"]), 10)

    def test_out_of_range_page_shows_the_last_page(self):
        response = self.page(page=999)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["page_obj"].number, 4)

    def test_page_links_keep_the_filters(self):
        response = self.page(q="dev", page_size=10)
        self.assertContains(response, "?q=dev&amp;page_size=10&amp;page=2")


class PageSmokeTests(TestCase):
    """Every page renders for the people who may open it."""

    @classmethod
    def setUpTestData(cls):
        cls.ceo = make_user("boss", role=Role.CEO)
        cls.project = Project.objects.create(name="Portal", description="Customer portal")
        cls.team = Team.objects.create(name="Phoenix", project=cls.project)
        cls.lead = make_user("lead", role=Role.TEAM_LEAD, team=cls.team)
        cls.team.leader = cls.lead
        cls.team.save()
        cls.dev = make_user("dev", team=cls.team)
        cls.role = Role.objects.create(name="QA")
        start = timezone.localdate() + timedelta(days=10)
        cls.leave = LeaveRequest.objects.create(
            requester=cls.dev, leave_type=LeaveType.PAID, start_date=start, end_date=start
        )
        cls.own_leave = LeaveRequest.objects.create(
            requester=cls.ceo, leave_type=LeaveType.UNPAID, start_date=start, end_date=start
        )

    def assert_pages_render(self, user, urls):
        self.client.force_login(user)
        for url in urls:
            with self.subTest(user=user.username, url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_ceo_pages(self):
        user, role, team, project = self.dev, self.role, self.team, self.project
        self.assert_pages_render(self.ceo, [
            reverse("core:dashboard"),
            reverse("accounts:password_change"),
            reverse("accounts:user_list"),
            reverse("accounts:user_create"),
            reverse("accounts:user_detail", args=[user.pk]),
            reverse("accounts:user_update", args=[user.pk]),
            reverse("accounts:user_delete", args=[user.pk]),
            reverse("accounts:user_set_password", args=[user.pk]),
            reverse("accounts:role_list"),
            reverse("accounts:role_create"),
            reverse("accounts:role_detail", args=[role.pk]),
            reverse("accounts:role_update", args=[role.pk]),
            reverse("accounts:role_delete", args=[role.pk]),
            reverse("teams:list"),
            reverse("teams:create"),
            reverse("teams:detail", args=[team.pk]),
            reverse("teams:update", args=[team.pk]),
            reverse("teams:delete", args=[team.pk]),
            reverse("projects:list"),
            reverse("projects:create"),
            reverse("projects:detail", args=[project.pk]),
            reverse("projects:update", args=[project.pk]),
            reverse("projects:delete", args=[project.pk]),
            reverse("leaves:my_list"),
            reverse("leaves:choose_type"),
            reverse("leaves:create", args=["paid"]),
            reverse("leaves:create", args=["unpaid"]),
            reverse("leaves:create", args=["sick"]),
            reverse("leaves:approvals"),
            reverse("leaves:detail", args=[self.leave.pk]),
            reverse("leaves:update", args=[self.own_leave.pk]),
            reverse("leaves:delete", args=[self.own_leave.pk]),
        ])

    def test_team_lead_and_developer_pages(self):
        common = [
            reverse("core:dashboard"),
            reverse("accounts:user_list"),
            reverse("accounts:user_detail", args=[self.ceo.pk]),
            reverse("accounts:role_list"),
            reverse("teams:detail", args=[self.team.pk]),
            reverse("projects:detail", args=[self.project.pk]),
            reverse("leaves:my_list"),
            reverse("leaves:detail", args=[self.leave.pk]),
        ]
        self.assert_pages_render(self.lead, [*common, reverse("leaves:approvals")])
        self.assert_pages_render(self.dev, [*common, reverse("leaves:update", args=[self.leave.pk])])


class SeedDemoCommandTests(MediaTestCase):
    def test_seed_demo_loads_data_once(self):
        call_command("seed_demo", password="Seed-Test-Pass-1", stdout=io.StringIO())
        self.assertTrue(LeaveRequest.objects.filter(leave_type=LeaveType.SICK).exclude(attachment="").exists())
        count = LeaveRequest.objects.count()
        call_command("seed_demo", stdout=io.StringIO())  # a second run changes nothing
        self.assertEqual(LeaveRequest.objects.count(), count)
        self.assertTrue(self.client.login(username="ceo", password="Seed-Test-Pass-1"))
        self.assertEqual(self.client.get(reverse("leaves:approvals")).status_code, 200)


class UnicodeSearchTests(TestCase):
    """SQLite only folds ASCII letters; the app's ulower lookup handles Cyrillic too."""

    def test_cyrillic_search_ignores_letter_case(self):
        viewer = make_user("viewer")
        make_user("ivan.bg", first_name="Иван", last_name="Петров")
        self.client.force_login(viewer)
        response = self.client.get(reverse("accounts:user_list"), {"q": "иван ПЕТРОВ"})
        self.assertEqual([p.username for p in response.context["people"]], ["ivan.bg"])
