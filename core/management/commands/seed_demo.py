from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import Role
from leaves.models import LeaveRequest, LeaveType
from projects.models import Project
from teams.models import Team

# Shared password of every demo account. Local demo data only.
DEMO_PASSWORD = "vacation-demo-2026"

PROJECTS = [
    ("Customer Portal", "Self-service web portal where customers manage their accounts, invoices and support tickets."),
    ("Mobile Banking App", "iOS and Android app for everyday banking: payments, cards and push notifications."),
    ("Internal Tools", "Back-office tools for HR and finance, including this vacation manager."),
    ("Data Platform", "Central data warehouse and reporting pipelines. No team assigned yet."),
]

# team name -> project name
TEAMS = [
    ("Phoenix", "Customer Portal"),
    ("Orion", "Mobile Banking App"),
    ("Atlas", "Internal Tools"),
    ("Nova", None),
]

# username, first name, last name, role, team
PEOPLE = [
    ("ceo", "Elena", "Petrova", Role.CEO, None),
    ("ivan.georgiev", "Ivan", "Georgiev", Role.TEAM_LEAD, "Phoenix"),
    ("maria.ivanova", "Maria", "Ivanova", Role.TEAM_LEAD, "Orion"),
    ("nikolay.dimitrov", "Nikolay", "Dimitrov", Role.TEAM_LEAD, "Atlas"),
    ("georgi.todorov", "Georgi", "Todorov", Role.DEVELOPER, "Phoenix"),
    ("petya.stoyanova", "Petya", "Stoyanova", Role.DEVELOPER, "Phoenix"),
    ("dimitar.kolev", "Dimitar", "Kolev", Role.DEVELOPER, "Phoenix"),
    ("viktoria.nikolova", "Viktoria", "Nikolova", Role.DEVELOPER, "Orion"),
    ("aleksandar.popov", "Aleksandar", "Popov", Role.DEVELOPER, "Orion"),
    ("desislava.yordanova", "Десислава", "Йорданова", Role.DEVELOPER, "Orion"),
    ("stefan.marinov", "Stefan", "Marinov", Role.DEVELOPER, "Atlas"),
    ("radostina.vasileva", "Radostina", "Vasileva", Role.DEVELOPER, "Atlas"),
    ("kaloyan.hristov", "Kaloyan", "Hristov", Role.DEVELOPER, "Atlas"),
    ("yoana.petkova", "Yoana", "Petkova", Role.DEVELOPER, None),
    ("boris.iliev", "Boris", "Iliev", Role.DEVELOPER, None),
    ("simona.koleva", "Simona", "Koleva", Role.UNASSIGNED, None),
]

LEADS = {"Phoenix": "ivan.georgiev", "Orion": "maria.ivanova", "Atlas": "nikolay.dimitrov"}

# username, type, start (days from today; paid/unpaid move to the next weekday),
# length in days, half day, approved by (username or None), created N days ago,
# has sick note
LEAVE = [
    ("georgi.todorov", LeaveType.PAID, 10, 5, False, None, 2, False),
    ("georgi.todorov", LeaveType.PAID, -20, 3, False, "ivan.georgiev", 30, False),
    ("petya.stoyanova", LeaveType.SICK, -3, 3, False, None, 1, True),
    ("petya.stoyanova", LeaveType.PAID, 30, 2, False, None, 3, False),
    ("dimitar.kolev", LeaveType.PAID, -40, 5, False, "ivan.georgiev", 50, False),
    ("ivan.georgiev", LeaveType.PAID, 22, 5, False, None, 4, False),
    ("viktoria.nikolova", LeaveType.UNPAID, 5, 1, True, None, 1, False),
    ("aleksandar.popov", LeaveType.PAID, -1, 4, False, "maria.ivanova", 12, False),
    ("desislava.yordanova", LeaveType.PAID, 15, 5, False, None, 6, False),
    ("maria.ivanova", LeaveType.SICK, -10, 3, False, "ceo", 9, True),
    ("nikolay.dimitrov", LeaveType.PAID, -2, 7, False, "ceo", 20, False),
    ("stefan.marinov", LeaveType.PAID, 8, 3, False, None, 2, False),
    ("radostina.vasileva", LeaveType.UNPAID, 12, 1, False, None, 5, False),
    ("kaloyan.hristov", LeaveType.PAID, -60, 6, False, "nikolay.dimitrov", 75, False),
    ("yoana.petkova", LeaveType.PAID, 4, 2, False, None, 3, False),
    ("boris.iliev", LeaveType.SICK, 0, 3, False, None, 0, True),
    ("ceo", LeaveType.PAID, 35, 5, False, None, 7, False),
]


def shift_to_weekday(day):
    while day.weekday() >= 5:
        day += timedelta(days=1)
    return day


def build_demo_pdf(lines):
    """A tiny valid one-page PDF with a few lines of text."""

    def escape(text):
        return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    content = "BT /F1 16 Tf 72 740 Td 22 TL " + " ".join(f"({escape(line)}) Tj T*" for line in lines) + " ET"
    objects = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        "/Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>",
        f"<< /Length {len(content)} >>\nstream\n{content}\nendstream",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    output = bytearray(b"%PDF-1.4\n")
    offsets = []
    for number, body in enumerate(objects, start=1):
        offsets.append(len(output))
        output += f"{number} 0 obj\n{body}\nendobj\n".encode("latin-1")
    xref_position = len(output)
    output += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode()
    for offset in offsets:
        output += f"{offset:010d} 00000 n \n".encode()
    output += (
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_position}\n%%EOF\n"
    ).encode()
    return bytes(output)


class Command(BaseCommand):
    help = "Fill an empty database with demo people, teams, projects and leave requests."

    def add_arguments(self, parser):
        parser.add_argument(
            "--password",
            default=DEMO_PASSWORD,
            help="Password for every demo account (default: the one in this file).",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        User = get_user_model()
        if User.objects.filter(username="ceo").exists():
            self.stdout.write(self.style.WARNING("Demo data is already loaded (user 'ceo' exists). Nothing to do."))
            return

        roles = {role.name: role for role in Role.objects.all()}
        projects = {
            name: Project.objects.create(name=name, description=description)
            for name, description in PROJECTS
        }
        teams = {
            name: Team.objects.create(name=name, project=projects.get(project))
            for name, project in TEAMS
        }

        people = {}
        for username, first_name, last_name, role, team in PEOPLE:
            people[username] = User.objects.create_user(
                username=username,
                password=options["password"],
                first_name=first_name,
                last_name=last_name,
                role=roles[role],
                team=teams.get(team),
                is_staff=role == Role.CEO,
                is_superuser=role == Role.CEO,
            )
        for team_name, username in LEADS.items():
            team = teams[team_name]
            team.leader = people[username]
            team.save(update_fields=["leader"])

        today = timezone.localdate()
        now = timezone.now()
        for username, leave_type, offset, length, half_day, approver, created_days_ago, sick_note in LEAVE:
            start = today + timedelta(days=offset)
            if leave_type != LeaveType.SICK:  # people get sick on any day
                start = shift_to_weekday(start)
            end = start if half_day else start + timedelta(days=length - 1)
            leave = LeaveRequest(
                requester=people[username],
                leave_type=leave_type,
                start_date=start,
                end_date=end,
                half_day=half_day,
                approved=approver is not None,
                approved_by=people.get(approver),
                approved_at=now - timedelta(days=max(created_days_ago - 1, 0)) if approver else None,
            )
            if sick_note:
                person = people[username]
                pdf = build_demo_pdf([
                    "SICK NOTE (demo document)",
                    f"Patient: {person.username}",
                    f"Unfit for work from {start:%d.%m.%Y} to {end:%d.%m.%Y}",
                ])
                leave.attachment.save("sick-note.pdf", ContentFile(pdf), save=False)
            leave.save()
            LeaveRequest.objects.filter(pk=leave.pk).update(created_at=now - timedelta(days=created_days_ago, hours=offset % 7))

        self.stdout.write(self.style.SUCCESS(
            f"Created {len(people)} people, {len(teams)} teams, {len(projects)} projects "
            f"and {len(LEAVE)} leave requests."
        ))
        self.stdout.write(
            "Every demo account uses the same password (see README.md). "
            "Log in as 'ceo' (CEO), 'ivan.georgiev' (team lead) or 'georgi.todorov' (developer)."
        )
