import { useMemo, useState } from "preact/hooks";
import { html } from "../lib/html.js";
import { href } from "../lib/router.js";
import { useMediaQuery } from "../lib/hooks.js";
import { AWAY_TYPE } from "../data/mock.js";
import {
  addMonths,
  eachDay,
  endOfMonth,
  formatDayMonth,
  formatMonth,
  formatRange,
  formatWeekday,
  isWeekend,
  monthWeeks,
  overlaps,
  parseISO,
  startOfMonth,
  todayISO,
  weekdayIndex,
} from "../lib/dates.js";
import { useStore } from "../state/store.js";
import { HOLIDAYS, canSeeDetails, currentUserId, displayType, shortName, workingDays } from "../state/selectors.js";
import { Icon } from "../components/Icon.js";
import { Popover } from "../components/Popover.js";
import { Avatar, EmptyState, PageHeader, StatusPill, TypePill, plural } from "../components/ui.js";

const WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
const MAX_CHIPS = 3;

const isWorkday = (day) => !isWeekend(day) && !HOLIDAYS.has(day);
const covers = (request, day) => request.start <= day && request.end >= day;

function dayClass(base, day, today) {
  return [base, isWeekend(day) && "is-weekend", HOLIDAYS.has(day) && "is-holiday", day === today && "is-today", day < today && "is-past"]
    .filter(Boolean)
    .join(" ");
}

function describe(entry) {
  const { request, person, type } = entry;
  return `${person.name}, ${type.label}, ${formatRange(request.start, request.end)}, ${request.status}`;
}

export function TeamCalendar() {
  const { state, actions } = useStore();
  const viewerId = currentUserId(state);
  const today = todayISO();
  const [month, setMonth] = useState(startOfMonth(today));
  const [mode, setMode] = useState("month");
  const [teamId, setTeamId] = useState("all");
  const [typeId, setTypeId] = useState("all");
  const [showPending, setShowPending] = useState(true);
  const [details, setDetails] = useState(null);
  const narrow = useMediaQuery("(max-width: 720px)");
  const layout = mode === "month" && narrow ? "agenda" : mode;

  const weeks = useMemo(() => monthWeeks(month), [month]);
  const rangeStart = layout === "month" ? weeks[0][0] : month;
  const rangeEnd = layout === "month" ? weeks[weeks.length - 1][6] : endOfMonth(month);

  const people = useMemo(
    () => state.people.filter((person) => teamId === "all" || person.teamId === teamId),
    [state.people, teamId],
  );

  const entries = useMemo(() => {
    const ids = new Set(people.map((person) => person.id));
    return state.requests
      .filter((request) => request.status === "approved" || (showPending && request.status === "pending"))
      .filter((request) => ids.has(request.personId) && overlaps(request.start, request.end, rangeStart, rangeEnd))
      .map((request) => ({ request, person: state.peopleById.get(request.personId), type: displayType(state, request, viewerId) }))
      .filter((entry) => typeId === "all" || entry.type.id === typeId)
      .sort((a, b) => a.request.start.localeCompare(b.request.start) || a.person.name.localeCompare(b.person.name));
  }, [state.requests, people, showPending, typeId, rangeStart, rangeEnd, viewerId]);

  const holidays = [...HOLIDAYS.values()].filter((holiday) => holiday.date.startsWith(month.slice(0, 7)));
  const open = (event, list, day = null) => setDetails({ anchor: event.currentTarget, entries: list, day });
  const requestFrom = (day) => actions.openDrawer({ start: day, end: day });

  return html`
    <${PageHeader} title="Team calendar" subtitle="Who is away and when. Weekends and holidays are shaded; pending requests have a dashed outline.">
      <button class="btn btn-primary" type="button" onClick=${() => actions.openDrawer()}>
        <${Icon} name="plus" size=${16} strokeWidth=${2.2} />Request time off
      </button>
    <//>

    <section class="panel calendar" aria-label="Team calendar">
      <div class="cal-toolbar">
        <div class="cal-nav">
          <button class="btn btn-icon" type="button" aria-label="Previous month" onClick=${() => setMonth(addMonths(month, -1))}>
            <${Icon} name="chevronLeft" size=${18} />
          </button>
          <h2 class="cal-month" aria-live="polite">${formatMonth(month)}</h2>
          <button class="btn btn-icon" type="button" aria-label="Next month" onClick=${() => setMonth(addMonths(month, 1))}>
            <${Icon} name="chevronRight" size=${18} />
          </button>
          <button class="btn btn-default btn-sm" type="button" disabled=${month === startOfMonth(today)} onClick=${() => setMonth(startOfMonth(today))}>Today</button>
        </div>
        <div class="cal-controls">
          <div class="segmented" role="group" aria-label="Layout">
            ${[
              ["month", "Month", "grid"],
              ["timeline", "Timeline", "rows"],
            ].map(
              ([value, label, icon]) => html`<button key=${value} type="button" class=${mode === value ? "is-active" : ""} aria-pressed=${mode === value} onClick=${() => setMode(value)}>
                <${Icon} name=${icon} size=${15} />${label}
              </button>`,
            )}
          </div>
          <label class="select-field">
            <span class="visually-hidden">Team</span>
            <select class="select select-sm" value=${teamId} onChange=${(event) => setTeamId(event.currentTarget.value)}>
              <option value="all">All teams</option>
              ${state.teams.map((team) => html`<option key=${team.id} value=${team.id}>${team.name}</option>`)}
            </select>
          </label>
          <label class="select-field">
            <span class="visually-hidden">Type of leave</span>
            <select class="select select-sm" value=${typeId} onChange=${(event) => setTypeId(event.currentTarget.value)}>
              <option value="all">All types</option>
              ${state.leaveTypes.map((type) => html`<option key=${type.id} value=${type.id}>${type.label}</option>`)}
            </select>
          </label>
          <label class="switch">
            <input type="checkbox" checked=${showPending} onChange=${(event) => setShowPending(event.currentTarget.checked)} />
            <span class="switch-track" aria-hidden="true"></span>Pending
          </label>
        </div>
      </div>

      <${Legend} types=${state.leaveTypes} />

      ${layout === "month"
        ? html`<${MonthGrid} month=${month} weeks=${weeks} today=${today} entries=${entries} onOpen=${open} onRequest=${requestFrom} />`
        : layout === "agenda"
          ? html`<${Agenda} month=${month} today=${today} entries=${entries} onOpen=${open} />`
          : html`<${Timeline} month=${month} today=${today} entries=${entries} people=${people} teams=${state.teams} onOpen=${open} />`}

      ${holidays.length
        ? html`<div class="panel-footer cal-holidays">
            <span><${Icon} name="sun" size=${14} />Holidays in ${formatMonth(month)}:</span>
            <span>${holidays.map((holiday) => `${holiday.name} (${formatDayMonth(holiday.date)})`).join(" · ")}</span>
          </div>`
        : null}
    </section>

    ${details
      ? html`<${Popover} anchor=${details.anchor} onClose=${() => setDetails(null)} label=${details.day ? `Away on ${formatWeekday(details.day)}` : "Leave details"}>
          <${Details} details=${details} viewerId=${viewerId} onClose=${() => setDetails(null)} />
        <//>`
      : null}
  `;
}

function Legend({ types }) {
  return html`<ul class="cal-legend" aria-label="Legend">
    ${[...types, AWAY_TYPE].map(
      (type) => html`<li key=${type.id}><span class=${`legend-swatch is-${type.id}`} aria-hidden="true"></span>${type.label}</li>`,
    )}
    <li><span class="legend-swatch is-annual is-pending" aria-hidden="true"></span>Pending</li>
    <li><span class="legend-swatch is-holiday" aria-hidden="true"></span>Holiday</li>
    <li><span class="legend-swatch is-weekend" aria-hidden="true"></span>Weekend</li>
  </ul>`;
}

function MonthGrid({ month, weeks, today, entries, onOpen, onRequest }) {
  const monthKey = month.slice(0, 7);
  return html`<div class="month">
    <div class="month-head" aria-hidden="true">
      ${WEEKDAYS.map((day, index) => html`<div key=${day} class=${`month-weekday${index >= 5 ? " is-weekend" : ""}`}>${day}</div>`)}
    </div>
    ${weeks.map(
      (week) => html`<div key=${week[0]} class="month-week">
        ${week.map((day) => {
          const inMonth = day.startsWith(monthKey);
          const holiday = HOLIDAYS.get(day);
          const list = isWorkday(day) ? entries.filter((entry) => covers(entry.request, day)) : [];
          const shown = list.slice(0, MAX_CHIPS);
          const hidden = list.length - shown.length;
          const canRequest = inMonth && day >= today && isWorkday(day);
          return html`<div key=${day} class=${dayClass(`day${inMonth ? "" : " is-outside"}`, day, today)}>
            <div class="day-head">
              <span class="day-number">
                <span class="visually-hidden">${formatWeekday(day)}</span>
                <span aria-hidden="true">${parseISO(day).getDate()}</span>
              </span>
              ${holiday ? html`<span class="day-holiday" title=${holiday.name}>${holiday.name}</span>` : null}
              ${canRequest
                ? html`<button class="day-add" type="button" aria-label=${`Request time off from ${formatWeekday(day)}`} onClick=${() => onRequest(day)}>
                    <${Icon} name="plus" size=${14} strokeWidth=${2.2} />
                  </button>`
                : null}
            </div>
            <div class="day-chips">
              ${shown.map(
                (entry) => html`<button
                  key=${entry.request.id}
                  type="button"
                  class=${`chip is-${entry.type.id}${entry.request.status === "pending" ? " is-pending" : ""}`}
                  title=${describe(entry)}
                  aria-label=${describe(entry)}
                  onClick=${(event) => onOpen(event, [entry])}
                >
                  <span class="chip-dot" aria-hidden="true"></span><span class="chip-label">${shortName(entry.person)}</span>
                </button>`,
              )}
              ${hidden > 0
                ? html`<button class="chip-more" type="button" onClick=${(event) => onOpen(event, list, day)}>+${hidden} more</button>`
                : null}
            </div>
          </div>`;
        })}
      </div>`,
    )}
  </div>`;
}

function Agenda({ month, today, entries, onOpen }) {
  const rows = eachDay(month, endOfMonth(month))
    .filter(isWorkday)
    .map((day) => ({ day, list: entries.filter((entry) => covers(entry.request, day)) }))
    .filter((row) => row.list.length);

  if (!rows.length) {
    return html`<${EmptyState} icon="sun" title="No one is away this month" text="Try another month, team or type." />`;
  }
  return html`<ol class="agenda">
    ${rows.map(
      ({ day, list }) => html`<li key=${day} class=${dayClass("agenda-day", day, today)}>
        <p class="agenda-date">${formatWeekday(day)}${day === today ? html`<span class="today-tag">Today</span>` : null}</p>
        <ul class="agenda-list">
          ${list.map(
            (entry) => html`<li key=${entry.request.id}>
              <button type="button" class=${`agenda-item${entry.request.status === "pending" ? " is-pending" : ""}`} onClick=${(event) => onOpen(event, [entry])}>
                <${Avatar} person=${entry.person} size="sm" />
                <span class="agenda-name">${entry.person.name}</span>
                <${TypePill} type=${entry.type} />
              </button>
            </li>`,
          )}
        </ul>
      </li>`,
    )}
  </ol>`;
}

function Timeline({ month, today, entries, people, teams, onOpen }) {
  const days = eachDay(month, endOfMonth(month));
  const byPerson = new Map();
  for (const entry of entries) {
    if (!byPerson.has(entry.person.id)) byPerson.set(entry.person.id, []);
    byPerson.get(entry.person.id).push(entry);
  }
  const groups = teams
    .map((team) => ({ team, members: people.filter((person) => person.teamId === team.id) }))
    .filter((group) => group.members.length);

  return html`<div class="timeline-scroll" tabindex="0" role="region" aria-label="Timeline (scrolls sideways)">
    <div class="timeline" style=${{ "--days": days.length }}>
      <div class="tl-row tl-header">
        <div class="tl-name tl-corner" style=${{ gridColumn: 1, gridRow: 1 }}>Person</div>
        ${days.map(
          (day, index) => html`<div key=${day} class=${dayClass("tl-day", day, today)} style=${{ gridColumn: index + 2, gridRow: 1 }} title=${HOLIDAYS.get(day)?.name}>
            <span class="tl-weekday">${WEEKDAYS[weekdayIndex(day)].slice(0, 2)}</span>
            <span class="tl-date">${parseISO(day).getDate()}</span>
          </div>`,
        )}
      </div>
      ${groups.map(
        ({ team, members }) => html`<div key=${team.id} class="tl-group" role="group" aria-label=${team.name}>
          <div class="tl-team"><span>${team.name}</span><span class="tl-team-project">${team.project}</span></div>
          ${members.map(
            (person) => html`<div key=${person.id} class="tl-row">
              <div class="tl-name" style=${{ gridColumn: 1, gridRow: 1 }}>
                <${Avatar} person=${person} size="sm" />
                <span class="tl-person">${person.name}</span>
              </div>
              ${days.map(
                (day, index) => html`<div key=${day} class=${dayClass("tl-cell", day, today)} style=${{ gridColumn: index + 2, gridRow: 1 }}></div>`,
              )}
              ${(byPerson.get(person.id) ?? []).map(
                (entry) => html`<${Bar} key=${entry.request.id} entry=${entry} days=${days} onOpen=${onOpen} />`,
              )}
            </div>`,
          )}
        </div>`,
      )}
    </div>
  </div>`;
}

function Bar({ entry, days, onOpen }) {
  const { request, type } = entry;
  const first = days[0];
  const last = days[days.length - 1];
  const startIndex = request.start < first ? 0 : days.indexOf(request.start);
  const endIndex = request.end > last ? days.length - 1 : days.indexOf(request.end);
  const classes = [
    "tl-bar",
    `is-${type.id}`,
    request.status === "pending" && "is-pending",
    request.start < first && "is-clipped-start",
    request.end > last && "is-clipped-end",
  ]
    .filter(Boolean)
    .join(" ");
  return html`<button
    type="button"
    class=${classes}
    style=${{ gridColumn: `${startIndex + 2} / ${endIndex + 3}`, gridRow: 1 }}
    title=${describe(entry)}
    aria-label=${describe(entry)}
    onClick=${(event) => onOpen(event, [entry])}
  >
    ${endIndex - startIndex >= 2 ? html`<span class="tl-bar-label">${type.short}</span>` : null}
  </button>`;
}

function Details({ details, viewerId, onClose }) {
  const { state } = useStore();
  const { entries, day } = details;
  const holiday = day ? HOLIDAYS.get(day) : null;
  return html`<div class="details">
    ${day
      ? html`<div class="details-head">
          <p class="details-title">${formatWeekday(day)}</p>
          <p class="details-sub">${entries.length === 1 ? "1 person" : `${entries.length} people`} away${holiday ? ` · ${holiday.name}` : ""}</p>
        </div>`
      : null}
    <ul class="details-list">
      ${entries.map(({ request, person, type }) => {
        const reviewable = request.status === "pending" && state.persona === "manager" && person.managerId === viewerId;
        return html`<li key=${request.id} class="details-item">
          <${Avatar} person=${person} />
          <div class="details-main">
            <p class="details-name">${person.name}<span class="details-team">${state.teamsById.get(person.teamId).name}</span></p>
            <p class="details-pills"><${TypePill} type=${type} /><${StatusPill} status=${request.status} /></p>
            <p class="details-dates">${formatRange(request.start, request.end)} · ${plural(workingDays(request.start, request.end), "working day")}</p>
            ${request.note && canSeeDetails(state, request, viewerId) ? html`<p class="details-note">“${request.note}”</p>` : null}
            ${reviewable
              ? html`<a class="btn btn-default btn-sm details-action" href=${href("approvals")} onClick=${onClose}>
                  Review in Approvals<${Icon} name="arrowRight" size=${14} />
                </a>`
              : null}
          </div>
        </li>`;
      })}
    </ul>
  </div>`;
}
