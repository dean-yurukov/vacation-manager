import os
from datetime import timedelta

from django.test import override_settings
from django.urls import reverse
from django.utils import timezone

from accounts.models import Role
from core.testing import MediaTestCase, make_user, next_weekday, pdf_upload
from teams.models import Team

from .models import LeaveRequest, LeaveType


class LeaveTestCase(MediaTestCase):
    @classmethod
    def setUpTestData(cls):
        cls.ceo = make_user("boss", role=Role.CEO)
        cls.team = Team.objects.create(name="Phoenix")
        cls.lead = make_user("lead", role=Role.TEAM_LEAD, team=cls.team)
        cls.team.leader = cls.lead
        cls.team.save()
        cls.other_team = Team.objects.create(name="Orion")
        cls.other_lead = make_user("other.lead", role=Role.TEAM_LEAD, team=cls.other_team)
        cls.other_team.leader = cls.other_lead
        cls.other_team.save()
        cls.dev = make_user("dev", team=cls.team)
        cls.colleague = make_user("colleague", team=cls.team)
        cls.outsider = make_user("outsider", team=cls.other_team)
        cls.monday = next_weekday(days_ahead=7, weekday=0)

    def make_leave(self, requester=None, start=None, days=1, **extra):
        start = start or self.monday
        return LeaveRequest.objects.create(
            requester=requester or self.dev,
            leave_type=extra.pop("leave_type", LeaveType.PAID),
            start_date=start,
            end_date=start + timedelta(days=days - 1),
            **extra,
        )

    def post_leave(self, leave_type="paid", **data):
        return self.client.post(reverse("leaves:create", args=[leave_type]), data)


class LeaveFormTests(LeaveTestCase):
    def setUp(self):
        self.client.force_login(self.dev)

    def test_paid_leave_request_is_created_as_pending(self):
        response = self.post_leave(
            start_date=self.monday.isoformat(),
            end_date=(self.monday + timedelta(days=4)).isoformat(),
        )
        leave = LeaveRequest.objects.get()
        self.assertRedirects(response, leave.get_absolute_url())
        self.assertEqual(leave.requester, self.dev)
        self.assertEqual(leave.leave_type, LeaveType.PAID)
        self.assertFalse(leave.approved)
        self.assertEqual(leave.working_days, 5)

    def test_end_date_cannot_be_before_start_date(self):
        response = self.post_leave(
            start_date=self.monday.isoformat(),
            end_date=(self.monday - timedelta(days=1)).isoformat(),
        )
        self.assertFormError(response.context["form"], "end_date", "The end date cannot be before the start date.")
        self.assertFalse(LeaveRequest.objects.exists())

    def test_paid_and_unpaid_leave_cannot_start_in_the_past(self):
        yesterday = timezone.localdate() - timedelta(days=1)
        for leave_type in ("paid", "unpaid"):
            with self.subTest(leave_type=leave_type):
                response = self.post_leave(leave_type, start_date=yesterday.isoformat(), end_date=self.monday.isoformat())
                self.assertFormError(response.context["form"], "start_date", "Paid and unpaid leave cannot start in the past.")

    def test_leave_cannot_be_requested_more_than_a_year_ahead(self):
        start = timezone.localdate() + timedelta(days=400)
        response = self.post_leave(start_date=start.isoformat(), end_date=start.isoformat())
        self.assertFormError(response.context["form"], "start_date", "Leave can be requested at most one year in advance.")

    def test_half_day_must_be_a_single_day(self):
        response = self.post_leave(
            start_date=self.monday.isoformat(),
            end_date=(self.monday + timedelta(days=1)).isoformat(),
            half_day="on",
        )
        self.assertFormError(response.context["form"], "half_day", "A half-day leave must start and end on the same day.")

    def test_half_day_leave(self):
        self.post_leave("unpaid", start_date=self.monday.isoformat(), end_date=self.monday.isoformat(), half_day="on")
        leave = LeaveRequest.objects.get()
        self.assertTrue(leave.half_day)
        self.assertEqual(leave.working_days, 0.5)

    def test_weekend_only_leave_is_rejected(self):
        saturday = next_weekday(days_ahead=7, weekday=5)
        response = self.post_leave(start_date=saturday.isoformat(), end_date=(saturday + timedelta(days=1)).isoformat())
        self.assertFormError(response.context["form"], "end_date", "These dates fall on a weekend. Include at least one working day.")

    def test_overlapping_requests_are_rejected(self):
        self.make_leave(start=self.monday, days=3)
        response = self.post_leave(
            start_date=(self.monday + timedelta(days=2)).isoformat(),
            end_date=(self.monday + timedelta(days=4)).isoformat(),
        )
        self.assertIn("overlap", response.context["form"].non_field_errors()[0])
        self.assertEqual(LeaveRequest.objects.count(), 1)

    def test_empty_dates_are_rejected(self):
        response = self.post_leave(start_date="", end_date="")
        form = response.context["form"]
        self.assertEqual(form.errors["start_date"], ["This field is required."])
        self.assertEqual(form.errors["end_date"], ["This field is required."])

    def test_unknown_leave_type_is_a_404(self):
        self.assertEqual(self.client.get(reverse("leaves:create", args=["holiday"])).status_code, 404)


class SickLeaveTests(LeaveTestCase):
    def setUp(self):
        self.client.force_login(self.dev)
        self.three_days_ago = timezone.localdate() - timedelta(days=3)

    def test_sick_leave_form_has_no_half_day_option(self):
        response = self.client.get(reverse("leaves:create", args=["sick"]))
        self.assertNotIn("half_day", response.context["form"].fields)
        self.assertIn("attachment", response.context["form"].fields)

    def test_sick_leave_needs_a_sick_note(self):
        response = self.post_leave("sick", start_date=self.three_days_ago.isoformat(), end_date=self.three_days_ago.isoformat())
        self.assertFormError(response.context["form"], "attachment", "This field is required.")
        self.assertFalse(LeaveRequest.objects.exists())

    def test_sick_leave_can_be_backdated_and_ignores_half_day(self):
        response = self.post_leave(
            "sick",
            start_date=self.three_days_ago.isoformat(),
            end_date=timezone.localdate().isoformat(),
            half_day="on",
            attachment=pdf_upload(),
        )
        leave = LeaveRequest.objects.get()
        self.assertRedirects(response, leave.get_absolute_url())
        self.assertTrue(leave.is_sick)
        self.assertFalse(leave.half_day)
        self.assertTrue(leave.attachment.name.startswith("sick_notes/"))

    def test_sick_leave_cannot_be_backdated_more_than_30_days(self):
        start = timezone.localdate() - timedelta(days=31)
        response = self.post_leave("sick", start_date=start.isoformat(), end_date=start.isoformat(), attachment=pdf_upload())
        self.assertFormError(response.context["form"], "start_date", "Sick leave can be backdated by at most 30 days.")

    def test_sick_note_must_really_be_a_pdf_or_image(self):
        fake = pdf_upload(content=b"MZ this is not a pdf")
        response = self.post_leave("sick", start_date=self.three_days_ago.isoformat(), end_date=self.three_days_ago.isoformat(), attachment=fake)
        self.assertFormError(response.context["form"], "attachment", "This file is not a valid PDF, JPG or PNG document.")

    def test_sick_note_must_have_an_allowed_extension(self):
        upload = pdf_upload(name="note.exe")
        response = self.post_leave("sick", start_date=self.three_days_ago.isoformat(), end_date=self.three_days_ago.isoformat(), attachment=upload)
        self.assertFormError(response.context["form"], "attachment", "Upload the sick note as a PDF, JPG or PNG file.")

    @override_settings(VACATION_MAX_ATTACHMENT_MB=1)
    def test_sick_note_size_is_limited(self):
        big = pdf_upload(content=b"%PDF-" + b"0" * (1024 * 1024))
        response = self.post_leave("sick", start_date=self.three_days_ago.isoformat(), end_date=self.three_days_ago.isoformat(), attachment=big)
        self.assertIn("The limit is 1 MB.", response.context["form"].errors["attachment"][0])

    def test_editing_keeps_the_existing_sick_note(self):
        self.post_leave("sick", start_date=self.three_days_ago.isoformat(), end_date=self.three_days_ago.isoformat(), attachment=pdf_upload())
        leave = LeaveRequest.objects.get()
        original = leave.attachment.name
        new_end = timezone.localdate()
        response = self.client.post(reverse("leaves:update", args=[leave.pk]), {
            "start_date": self.three_days_ago.isoformat(), "end_date": new_end.isoformat(),
        })
        self.assertRedirects(response, leave.get_absolute_url())
        leave.refresh_from_db()
        self.assertEqual(leave.end_date, new_end)
        self.assertEqual(leave.attachment.name, original)


class OwnRequestTests(LeaveTestCase):
    def test_requester_edits_and_deletes_a_pending_request(self):
        leave = self.make_leave()
        self.client.force_login(self.dev)
        new_end = self.monday + timedelta(days=1)
        self.client.post(reverse("leaves:update", args=[leave.pk]), {
            "start_date": self.monday.isoformat(), "end_date": new_end.isoformat(),
        })
        leave.refresh_from_db()
        self.assertEqual(leave.end_date, new_end)

        response = self.client.post(reverse("leaves:delete", args=[leave.pk]))
        self.assertRedirects(response, reverse("leaves:my_list"))
        self.assertFalse(LeaveRequest.objects.exists())

    def test_approved_requests_cannot_be_edited_or_deleted(self):
        leave = self.make_leave(approved=True)
        self.client.force_login(self.dev)
        self.assertEqual(self.client.get(reverse("leaves:update", args=[leave.pk])).status_code, 403)
        self.assertEqual(self.client.post(reverse("leaves:delete", args=[leave.pk])).status_code, 403)
        self.assertTrue(LeaveRequest.objects.filter(pk=leave.pk).exists())

    def test_nobody_else_edits_or_deletes_my_request(self):
        leave = self.make_leave()
        for intruder in (self.colleague, self.lead, self.ceo):
            with self.subTest(user=intruder.username):
                self.client.force_login(intruder)
                self.assertEqual(self.client.post(reverse("leaves:delete", args=[leave.pk])).status_code, 403)
        self.assertTrue(LeaveRequest.objects.filter(pk=leave.pk).exists())

    def test_requests_are_private_to_requester_and_reviewers(self):
        leave = self.make_leave()
        expected = {self.dev: 200, self.lead: 200, self.ceo: 200, self.colleague: 403, self.other_lead: 403}
        for user, status in expected.items():
            with self.subTest(user=user.username):
                self.client.force_login(user)
                self.assertEqual(self.client.get(leave.get_absolute_url()).status_code, status)

    def test_my_list_shows_only_my_requests(self):
        mine = self.make_leave()
        self.make_leave(requester=self.colleague)
        self.client.force_login(self.dev)
        response = self.client.get(reverse("leaves:my_list"))
        self.assertEqual(list(response.context["leave_requests"]), [mine])

    def test_my_list_filters_by_creation_date(self):
        old = self.make_leave(start=self.monday)
        new = self.make_leave(start=self.monday + timedelta(days=7))
        LeaveRequest.objects.filter(pk=old.pk).update(created_at=timezone.now() - timedelta(days=20))
        self.client.force_login(self.dev)
        since = (timezone.localdate() - timedelta(days=5)).isoformat()
        response = self.client.get(reverse("leaves:my_list"), {"created_after": since})
        self.assertEqual(list(response.context["leave_requests"]), [new])


class ApprovalTests(LeaveTestCase):
    def approve(self, user, leave):
        self.client.force_login(user)
        return self.client.post(reverse("leaves:approve", args=[leave.pk]))

    def test_team_lead_approves_a_team_members_request(self):
        leave = self.make_leave()
        response = self.approve(self.lead, leave)
        self.assertRedirects(response, reverse("leaves:approvals"))
        leave.refresh_from_db()
        self.assertTrue(leave.approved)
        self.assertEqual(leave.approved_by, self.lead)
        self.assertIsNotNone(leave.approved_at)

    def test_team_lead_cannot_approve_their_own_request(self):
        leave = self.make_leave(requester=self.lead)
        self.assertEqual(self.approve(self.lead, leave).status_code, 403)
        leave.refresh_from_db()
        self.assertFalse(leave.approved)

    def test_team_lead_cannot_approve_another_teams_request(self):
        leave = self.make_leave(requester=self.outsider)
        self.assertEqual(self.approve(self.lead, leave).status_code, 403)

    def test_team_lead_on_leave_cannot_approve_so_the_ceo_does(self):
        today = timezone.localdate()
        self.make_leave(requester=self.lead, start=today, days=2, approved=True)
        leave = self.make_leave()
        self.assertEqual(self.approve(self.lead, leave).status_code, 403)
        self.assertEqual(self.approve(self.ceo, leave).status_code, 302)
        leave.refresh_from_db()
        self.assertEqual(leave.approved_by, self.ceo)

    def test_ceo_approves_anyone_including_team_leads_and_themself(self):
        for requester in (self.dev, self.lead, self.ceo):
            with self.subTest(requester=requester.username):
                leave = self.make_leave(requester=requester)
                self.approve(self.ceo, leave)
                leave.refresh_from_db()
                self.assertTrue(leave.approved)

    def test_developers_cannot_approve(self):
        leave = self.make_leave(requester=self.colleague)
        self.assertEqual(self.approve(self.dev, leave).status_code, 403)
        self.assertEqual(self.client.get(reverse("leaves:approvals")).status_code, 403)

    def test_rejecting_deletes_the_request(self):
        leave = self.make_leave()
        self.client.force_login(self.lead)
        response = self.client.post(reverse("leaves:reject", args=[leave.pk]))
        self.assertRedirects(response, reverse("leaves:approvals"))
        self.assertFalse(LeaveRequest.objects.filter(pk=leave.pk).exists())

    def test_approving_twice_is_refused(self):
        leave = self.make_leave(approved=True)
        self.assertEqual(self.approve(self.ceo, leave).status_code, 403)

    def test_approve_and_reject_need_post(self):
        leave = self.make_leave()
        self.client.force_login(self.ceo)
        self.assertEqual(self.client.get(reverse("leaves:approve", args=[leave.pk])).status_code, 405)
        self.assertEqual(self.client.get(reverse("leaves:reject", args=[leave.pk])).status_code, 405)

    def test_approval_queue_of_a_team_lead_holds_only_their_team(self):
        member_request = self.make_leave()
        self.make_leave(requester=self.lead)
        self.make_leave(requester=self.outsider)
        self.make_leave(requester=self.colleague, approved=True)
        self.client.force_login(self.lead)
        response = self.client.get(reverse("leaves:approvals"))
        self.assertEqual(list(response.context["leave_requests"]), [member_request])

    def test_approval_queue_of_the_ceo_holds_everyone(self):
        for requester in (self.dev, self.lead, self.outsider):
            self.make_leave(requester=requester)
        approved = self.make_leave(requester=self.colleague, approved=True)
        self.client.force_login(self.ceo)
        pending = self.client.get(reverse("leaves:approvals")).context["leave_requests"]
        self.assertEqual(len(pending), 3)
        approved_only = self.client.get(reverse("leaves:approvals"), {"status": "approved"}).context["leave_requests"]
        self.assertEqual(list(approved_only), [approved])


class AttachmentTests(LeaveTestCase):
    def setUp(self):
        self.client.force_login(self.dev)
        yesterday = (timezone.localdate() - timedelta(days=1)).isoformat()
        self.post_leave("sick", start_date=yesterday, end_date=yesterday, attachment=pdf_upload())
        self.leave = LeaveRequest.objects.get()

    def test_requester_and_reviewers_can_download_the_sick_note(self):
        url = reverse("leaves:attachment", args=[self.leave.pk])
        for user in (self.dev, self.lead, self.ceo):
            with self.subTest(user=user.username):
                self.client.force_login(user)
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                self.assertIn("attachment;", response["Content-Disposition"])
                self.assertTrue(b"".join(response.streaming_content).startswith(b"%PDF"))

    def test_others_cannot_download_the_sick_note(self):
        for user in (self.colleague, self.other_lead):
            with self.subTest(user=user.username):
                self.client.force_login(user)
                self.assertEqual(self.client.get(reverse("leaves:attachment", args=[self.leave.pk])).status_code, 403)

    def test_the_file_is_removed_with_the_request(self):
        path = self.leave.attachment.path
        self.assertTrue(os.path.exists(path))
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(reverse("leaves:delete", args=[self.leave.pk]))
        self.assertFalse(os.path.exists(path))
