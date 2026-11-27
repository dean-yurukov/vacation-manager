# Vacation Manager: interactive prototype

A front-end prototype of the Vacation Manager with realistic mock data and a pretend
backend, so every screen works out of the box: request time off, cancel, approve,
reject, filter and switch between an employee and a manager. It follows the design
system in [`../DESIGN.md`](../DESIGN.md) and adds a dark mode.

It is separate from the Django app in the parent folder; nothing here changes it.

## Run it

```powershell
python prototype/serve.py
```

Then open <http://127.0.0.1:5500/>. ES modules need a real web server, so opening
`index.html` from the file system does not work. Preact, htm and the IBM Plex Sans font
load from CDNs, so the browser needs internet access.

There is no build step and nothing to install: the code is plain ES modules.

## What to try

- **Switch views** at the bottom of the sidebar: *Employee* is Georgi Todorov (developer
  in team Phoenix); *Manager* is Ivan Georgiev, Phoenix's team lead.
- **Request time off** from the sidebar button, the Overview's quick request, or the
  **+** on any future working day in the team calendar.
- As the manager, open **Approvals**: approve in one click, or reject with a note.
- Every cancel, approval and rejection shows a toast with **Undo**.
- **Reset demo** in the sidebar restores the original sample data. Data and preferences
  are kept in `localStorage`.

## Features

| Area | What it does |
|---|---|
| Overview | Greeting and a one-line summary; annual balance (used, upcoming, pending, remaining) with a stacked bar; workation balance; sick and unpaid day counts; your upcoming time off; quick request; who is away today and in the next 14 days (your team or everyone). Managers also get their approval queue. |
| Team calendar | Month grid with colour-coded name chips, or a timeline with one row per person, grouped by team. Filters by team and type, a "Pending" switch, weekend and public-holiday shading, and the month's holidays listed below. Click any entry for details. On phones the month becomes an agenda list. |
| Request drawer | Four types (annual, sick, personal/unpaid, remote/workation); a live count of working days that skips weekends and holidays; a balance check per calendar year that blocks requests over the limit; overlap and past-date checks; a note of who else on the team is away; an optional note. |
| My requests | Search, status tabs (All / Pending / Approved / Rejected), type filter, rejection notes, and cancelling pending requests. |
| Approvals | Pending / Approved / Rejected / All tabs with counts, search and type filter; for each request, the balance left if approved and who else is away then; one-click approve; reject with an optional note. |
| Everywhere | Light and dark themes, toasts with undo, empty states, loading states on every action, keyboard support (focus-trapped drawer, Escape to close, visible focus) and reduced-motion support. |

**Holidays** are Bulgarian public holidays, including Orthodox Easter (computed) and the
weekday given off when a holiday falls on a weekend, plus a company day off on 31 December.

**Privacy:** sick leave and request notes are visible only to the employee and their
manager. Everyone else sees sick leave as "Out of office".

## Architecture

```
prototype/
├── index.html            import map (Preact, hooks, htm), fonts, styles, theme before first paint
├── serve.py              tiny static server with correct MIME types
├── styles/
│   ├── tokens.css        colours, shadows and motion for light and dark
│   ├── base.css          reset, typography, app shell (sidebar, top bar, content)
│   ├── components.css    buttons, fields, pills, panels, tabs, drawer, toasts, popover
│   └── views.css         overview, calendar (month, agenda, timeline), request lists
└── src/
    ├── main.js           mounts <App/>
    ├── app.js            shell, routing, drawer and toasts
    ├── lib/              html (htm + Preact), dates, holidays, hash router, hooks
    ├── data/
    │   ├── mock.js       people, teams, leave types, allowances, seed requests
    │   └── api.js        async mock backend over localStorage
    ├── state/
    │   ├── store.js      context + reducer + actions (submit, cancel, decide, undo)
    │   ├── selectors.js  balances, approval queues, team conflicts, privacy rules
    │   └── useRequestForm.js  validation shared by the drawer and the quick request
    ├── components/       Sidebar, RequestForm (drawer), QuickRequest, Toasts, Popover,
    │                     Drawer, BalanceMeter, filters, Icon and small UI pieces
    └── views/            Overview, TeamCalendar, MyRequests, Approvals
```

Data flows one way: views read the store through `useStore()`, call an action, the action
calls `api`, and the reply is saved back into the store. Everything the screens derive
(balances, conflicts, counts) lives in `selectors.js` as plain functions.

### Connecting a real backend

Only [`src/data/api.js`](src/data/api.js) knows where data lives. Replace each method body
with a `fetch()` call that returns the same JSON shape, for example REST endpoints in the
Django app next door:

| Method | Suggested endpoint |
|---|---|
| `bootstrap()` | `GET /api/bootstrap` → people, teams, leave types, requests |
| `createRequest(input)` | `POST /api/requests` |
| `cancelRequest(id)` | `POST /api/requests/{id}/cancel` |
| `decideRequest(id, decision)` | `POST /api/requests/{id}/decision` |
| `restoreRequest(snapshot)` | an "undo" endpoint, or drop Undo |

Errors thrown by `api` (for example an `ApiError` with a message from the server) already
appear as toasts. The view switcher would become the signed-in user.
