# Vacation Manager

A Django web application for managing leave inside a company: people, roles, teams,
projects, and requests for paid, unpaid and sick leave with an approval flow.
It implements the "Мениджър на отпуски" project specification.

- **Database:** SQLite (Django ORM, migrations included)
- **Web app:** Django 5.2 LTS, server-rendered templates, Bootstrap 5.3
- **Python:** 3.10 – 3.13

## Quick start (Windows PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_demo
.\.venv\Scripts\python.exe manage.py runserver
```

Then open <http://127.0.0.1:8000/>. On macOS/Linux use `.venv/bin/python` instead.

`seed_demo` fills an empty database with 16 people, 4 teams, 4 projects and 17 leave
requests dated around today, so every feature has something to show. To start with an
empty company instead, skip it and create your own CEO:

```powershell
.\.venv\Scripts\python.exe manage.py createsuperuser
```

Superusers automatically get the **CEO** role.

### Demo accounts

All demo accounts share the password **`vacation-demo-2026`** (set in
`core/management/commands/seed_demo.py`, or pass `--password` to `seed_demo`).

| Username | Role | What to try |
|---|---|---|
| `ceo` | CEO | Manage everything; approve anyone's leave (also opens the Django admin) |
| `ivan.georgiev` | Team Lead of **Phoenix** | Approve or reject requests of Phoenix members |
| `nikolay.dimitrov` | Team Lead of **Atlas** | On leave today: his team's requests go to the CEO |
| `georgi.todorov` | Developer | Request, edit and delete your own leave |
| `simona.koleva` | Unassigned | A new hire waiting for a role |

These are local demo credentials. Change them, or skip `seed_demo`, on any real server.

### Tests

```powershell
.\.venv\Scripts\python.exe manage.py test
```

88 tests cover permissions, validation, pagination, filtering, the approval rules and
file handling.

## How the specification maps to the app

### Users (`accounts` app)
- Custom user model with username, password, first name, last name, role and team.
- CEOs create, edit and delete users and can set a new password for anyone.
- **People** page: paginated list; one search box matches username, first name,
  last name or role, plus a role filter.
- User detail page shows the user's details, the team they lead, and (for CEOs) a
  form to set the user's team.
- Anyone can sign up at `/register/`. New accounts get the **Unassigned** role and no
  team until a CEO assigns them (turn sign-up off with `VACATION_ALLOW_SIGNUP=0`).

### Roles (`accounts` app)
- Built-in roles **CEO**, **Team Lead**, **Developer**, **Unassigned** are created by a
  migration.
- **Roles** page lists each role with its number of users; a role's page lists its users
  (paginated).
- CEOs can create, rename and delete roles. The four built-in roles are protected because
  permissions depend on them. Deleting a custom role moves its users to **Unassigned**.

### Teams (`teams` app)
- A team has a name, a project, members ("developers") and a team lead.
- CEO-only create, edit and delete. Teams can be filtered by team name or project name.
- The detail page lists the members and the lead, with buttons to add or remove members.
- Only users with the **Team Lead** role can lead a team, one team each, and the lead is
  also a member. If a lead's role changes or they leave the team, the team loses its lead.

### Projects (`projects` app)
- A project has a name, a description and the teams working on it.
- CEO-only create, edit and delete; filter by name or description.
- The detail page lists the teams, with buttons to add or remove a team.

### Pagination
Every list page shows 10 rows by default. A **Per page** selector switches to 25 or 50,
and filters are kept while paging.

### Leave requests (`leaves` app)
- A request has: from date, to date, creation date, half day (yes/no), approved (yes/no),
  requester, and for sick leave an attached sick note.
- **Sick leave** requires a sick note (PDF, JPG or PNG, up to 5 MB) and has no half-day
  option. The note can be downloaded by the requester and their reviewers only. It is
  never served as a public file.
- People see their own requests (paginated, filterable by "created on or after" date,
  type and status), and can edit or delete them until they are approved.
- **Approvals** page:
  - a CEO reviews everyone's requests;
  - a team lead reviews their own team members' requests;
  - "Reject" deletes the request, as the specification says.

### Approval rules
A request can only be approved by someone who ranks higher than the requester:

1. The requester's **team lead** may approve it, but never their own request.
2. If that team lead is **on leave** today, they cannot approve, and the request goes to
   a **CEO**. The CEO's approvals page marks these rows "Lead on leave".
3. A **CEO** may approve any request. Nobody ranks above a CEO, so a CEO may also
   approve their own requests.

"On leave" means having an approved request that covers today.

### Validation
Every form is validated on the server:
- empty or whitespace-only values are rejected;
- every text field has a maximum length;
- names may contain only letters, Latin or Cyrillic;
- names of roles, teams, projects and usernames are unique regardless of letter case.

Leave requests also check that:
- the end date is not before the start date;
- paid and unpaid leave does not start in the past, and sick leave is backdated at most
  30 days;
- a request starts at most one year ahead and lasts at most 365 days;
- a half day is a single day, and paid or unpaid leave includes at least one working day;
- a request does not overlap the requester's other requests;
- an uploaded sick note really is a PDF, JPG or PNG file (its content is checked, not
  only its file name).

## Decisions where the specification left room

- **Who can see what:** listing and viewing people, roles, teams and projects is open to
  every signed-in user (a company directory). Creating, changing and deleting them is
  CEO-only. Leave requests are private to the requester and their reviewers.
- **CEO's own leave:** approved by a CEO, possibly the same person (rule 3 above).
- **Reject = delete:** the specification says a request that is not approved "can be
  deleted", so the Reject button deletes it.
- **Language:** the interface is in English. Search and validation work with Cyrillic
  names too: SQLite only compares ASCII letters case-insensitively, so the app registers
  a small Unicode-aware lowercase function (`core/lookups.py`).

## Project layout

```
vacation_manager/   settings and root URLs
core/               dashboard, shared mixins (pagination, CEO-only), seed_demo command
accounts/           User and Role models, sign-in, people and role pages
teams/              Team model and pages
projects/           Project model and pages
leaves/             LeaveRequest model, forms, approval flow, sick-note downloads
templates/          base layout and shared includes
static/css/app.css  styling on top of Bootstrap
```

## Configuration

Environment variables (all optional for local use):

| Variable | Default | Meaning |
|---|---|---|
| `DJANGO_SECRET_KEY` | development key | **Set this in production** |
| `DJANGO_DEBUG` | `1` | Set to `0` in production |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1,[::1]` | Comma-separated host names |
| `DJANGO_DB_PATH` | `db.sqlite3` | SQLite database file |
| `DJANGO_MEDIA_ROOT` | `media/` | Where sick notes are stored |
| `VACATION_ALLOW_SIGNUP` | `1` | Allow self sign-up |

Bootstrap and Bootstrap Icons load from the jsDelivr CDN and the IBM Plex Sans font from
Google Fonts, so the browser needs internet access for the full styling.

## Design

The interface follows [PRODUCT.md](PRODUCT.md): calm and professional, with the blue
accent for actions and selection and the orange sun as the brand mark. The visual system
(colours, type, components and rules) is written down in [DESIGN.md](DESIGN.md); the
tokens themselves live in `static/css/app.css`.

## Interactive prototype

[`prototype/`](prototype/README.md) holds a separate front-end prototype of a richer
version of the product: team calendar, leave balances, dark mode, and an employee/manager
switch, all running on mock data in the browser. Start it with
`python prototype/serve.py`. It does not change the Django app.
