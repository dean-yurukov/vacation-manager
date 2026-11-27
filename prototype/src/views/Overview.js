import { useState } from "preact/hooks";
import { html } from "../lib/html.js";
import { href } from "../lib/router.js";
import { ALLOWANCES } from "../data/mock.js";
import { addDays, formatLong, formatRange, formatWeekday, relativeDay, todayISO, yearOf } from "../lib/dates.js";
import { useStore } from "../state/store.js";
import {
  ACTIVE,
  approvedDays,
  balanceFor,
  byStart,
  currentUserId,
  displayType,
  firstName,
  managedRequests,
  workingDays,
} from "../state/selectors.js";
import { BalanceMeter } from "../components/BalanceMeter.js";
import { Icon } from "../components/Icon.js";
import { QuickRequest } from "../components/QuickRequest.js";
import { Avatar, EmptyState, PageHeader, Spinner, StatusPill, TypePill, TypeTile, plural } from "../components/ui.js";

const AWAY_WINDOW_DAYS = 14;
const greeting = (hour) => (hour < 12 ? "Good morning" : hour < 18 ? "Good afternoon" : "Good evening");

export function Overview() {
  const { state, actions } = useStore();
  const userId = currentUserId(state);
  const user = state.peopleById.get(userId);
  const isManager = state.persona === "manager";
  const today = todayISO();
  const year = yearOf(today);

  const annual = balanceFor(state.requests, userId, "annual", year, today);
  const remote = balanceFor(state.requests, userId, "remote", year, today);
  const mine = state.requests.filter((request) => request.personId === userId);
  const upcoming = mine.filter((request) => ACTIVE.has(request.status) && request.end >= today).sort(byStart);
  const nextLeave = upcoming.find((request) => request.status === "approved");
  const queue = isManager ? managedRequests(state, userId).filter((request) => request.status === "pending").sort(byStart) : [];
  const awayToday = state.requests.filter(
    (request) => request.status === "approved" && request.start <= today && request.end >= today && request.personId !== userId,
  );

  const summary = html`<ul class="summary-line">
    ${isManager
      ? html`<li><${Icon} name="inbox" size=${16} /><a href=${href("approvals")}><strong>${queue.length}</strong> waiting for your decision</a></li>`
      : null}
    <li><${Icon} name="plane" size=${16} /><span><strong>${annual.available}</strong> annual days left</span></li>
    <li><${Icon} name="users" size=${16} /><span><strong>${awayToday.length}</strong> ${awayToday.length === 1 ? "person" : "people"} away today</span></li>
    ${nextLeave
      ? html`<li><${Icon} name="calendar" size=${16} /><span>Your next leave starts <strong>${relativeDay(nextLeave.start, today)}</strong></span></li>`
      : null}
  </ul>`;

  return html`
    <${PageHeader} eyebrow=${formatLong(today)} title=${`${greeting(new Date().getHours())}, ${firstName(user)}`} meta=${summary}>
      <button class="btn btn-primary" type="button" onClick=${() => actions.openDrawer()}>
        <${Icon} name="plus" size=${16} strokeWidth=${2.2} />Request time off
      </button>
    <//>
    <div class="overview-grid">
      <div class="overview-column">
        ${isManager ? html`<${DecisionQueue} queue=${queue} />` : null}
        <${BalancePanel}
          annual=${annual}
          remote=${remote}
          year=${year}
          sickDays=${approvedDays(state.requests, userId, "sick", year)}
          unpaidDays=${approvedDays(state.requests, userId, "unpaid", year)}
        />
        <${UpcomingPanel} upcoming=${upcoming} today=${today} />
      </div>
      <div class="overview-column">
        <${QuickRequest} />
        <${AwayPanel} userId=${userId} today=${today} />
      </div>
    </div>`;
}

function DecisionQueue({ queue }) {
  const { state, actions } = useStore();
  const shown = queue.slice(0, 4);
  return html`<section class="panel" aria-labelledby="queue-title">
    <div class="panel-header">
      <h2 class="panel-title" id="queue-title">Waiting for your decision</h2>
      <a class="panel-link" href=${href("approvals")}>All approvals<${Icon} name="arrowRight" size=${14} /></a>
    </div>
    ${shown.length
      ? html`<ul class="item-list">
          ${shown.map((request) => {
            const person = state.peopleById.get(request.personId);
            const type = state.typesById.get(request.typeId);
            const busy = state.busy[request.id];
            return html`<li key=${request.id} class="item">
              <${Avatar} person=${person} />
              <div class="item-main">
                <p class="item-title">${person.name}</p>
                <p class="item-meta">
                  <${TypePill} type=${type} />
                  <span>${formatRange(request.start, request.end)} · ${plural(workingDays(request.start, request.end), "day")}</span>
                </p>
              </div>
              <div class="item-actions">
                <a class="btn btn-default btn-sm" href=${href("approvals")}>Review</a>
                <button class="btn btn-success btn-sm" type="button" disabled=${Boolean(busy)} onClick=${() => actions.decide(request, "approved")}>
                  ${busy === "approved" ? html`<${Spinner} />` : html`<${Icon} name="check" size=${14} strokeWidth=${2.4} />`}Approve
                </button>
              </div>
            </li>`;
          })}
        </ul>`
      : html`<${EmptyState} icon="checkCircle" title="You're all caught up" text="New requests from your team will show up here." />`}
    ${queue.length > shown.length
      ? html`<div class="panel-footer">
          <span>${plural(queue.length - shown.length, "more request")} waiting</span>
          <a class="panel-link" href=${href("approvals")}>Open approvals<${Icon} name="arrowRight" size=${14} /></a>
        </div>`
      : null}
  </section>`;
}

function BalancePanel({ annual, remote, year, sickDays, unpaidDays }) {
  const carried = annual.allowance - ALLOWANCES.annual;
  return html`<section class="panel" aria-labelledby="balance-title">
    <div class="panel-header">
      <div>
        <h2 class="panel-title" id="balance-title">Your time off in ${year}</h2>
        <p class="panel-sub">${annual.allowance} days of annual leave${carried > 0 ? `, including ${carried} carried over` : ""}</p>
      </div>
    </div>
    <div class="panel-body balance">
      <p class="balance-figure">
        <span class="balance-number">${annual.available}</span>
        <span class="balance-caption">days of annual leave left to book</span>
      </p>
      <${BalanceMeter}
        balance=${annual}
        label=${`Annual leave: ${annual.taken} used, ${annual.booked} upcoming, ${annual.pending} pending, ${annual.available} of ${annual.allowance} left`}
      />
      <dl class="stat-row">
        <${Stat} kind="taken" label="Used" value=${annual.taken} />
        <${Stat} kind="booked" label="Upcoming" value=${annual.booked} />
        <${Stat} kind="pending" label="Pending" value=${annual.pending} />
        <${Stat} kind="left" label="Remaining" value=${annual.available} />
      </dl>
    </div>
    <div class="balance-more">
      <div class="balance-mini">
        <div class="balance-mini-head">
          <span><${Icon} name="laptop" size=${15} />Workation</span>
          <span><strong>${remote.available}</strong> of ${remote.allowance} days left</span>
        </div>
        <${BalanceMeter} balance=${remote} size="sm" label=${`Workation: ${remote.available} of ${remote.allowance} days left`} />
      </div>
      <div class="balance-counts">
        <span><${Icon} name="thermometer" size=${15} />Sick days <strong>${sickDays}</strong></span>
        <span><${Icon} name="wallet" size=${15} />Unpaid days <strong>${unpaidDays}</strong></span>
      </div>
    </div>
  </section>`;
}

function Stat({ kind, label, value }) {
  return html`<div class="stat">
    <dt><span class=${`legend-dot is-${kind}`} aria-hidden="true"></span>${label}</dt>
    <dd>${value}</dd>
  </div>`;
}

function UpcomingPanel({ upcoming, today }) {
  const { state, actions } = useStore();
  return html`<section class="panel" aria-labelledby="upcoming-title">
    <div class="panel-header">
      <h2 class="panel-title" id="upcoming-title">Your upcoming time off</h2>
      <a class="panel-link" href=${href("requests")}>All requests<${Icon} name="arrowRight" size=${14} /></a>
    </div>
    ${upcoming.length
      ? html`<ul class="item-list">
          ${upcoming.slice(0, 5).map((request) => {
            const type = state.typesById.get(request.typeId);
            const when = request.start <= today ? "happening now" : `starts ${relativeDay(request.start, today)}`;
            return html`<li key=${request.id} class="item">
              <${TypeTile} type=${type} />
              <div class="item-main">
                <p class="item-title">${formatRange(request.start, request.end)}</p>
                <p class="item-meta">${type.label} · ${plural(workingDays(request.start, request.end), "working day")} · ${when}</p>
              </div>
              <${StatusPill} status=${request.status} />
            </li>`;
          })}
        </ul>`
      : html`<${EmptyState} icon="calendar" title="Nothing planned yet" text="Requests go to your manager, and the answer shows up here.">
          <button class="btn btn-default btn-sm" type="button" onClick=${() => actions.openDrawer()}>
            <${Icon} name="plus" size=${14} />Request time off
          </button>
        <//>`}
  </section>`;
}

function AwayPanel({ userId, today }) {
  const { state } = useStore();
  const [scope, setScope] = useState("team");
  const me = state.peopleById.get(userId);
  const until = addDays(today, AWAY_WINDOW_DAYS);
  const inScope = (request) =>
    request.personId !== userId && (scope === "everyone" || state.peopleById.get(request.personId).teamId === me.teamId);
  const approved = state.requests.filter((request) => request.status === "approved" && inScope(request));
  const now = approved.filter((request) => request.start <= today && request.end >= today).sort(byStart);
  const soon = approved.filter((request) => request.start > today && request.start <= until).sort(byStart);

  return html`<section class="panel" aria-labelledby="away-title">
    <div class="panel-header">
      <h2 class="panel-title" id="away-title">Away now and soon</h2>
      <div class="segmented segmented-sm" role="group" aria-label="Whose leave to show">
        ${[
          ["team", "My team"],
          ["everyone", "Everyone"],
        ].map(
          ([value, label]) => html`<button key=${value} type="button" class=${scope === value ? "is-active" : ""} aria-pressed=${scope === value} onClick=${() => setScope(value)}>${label}</button>`,
        )}
      </div>
    </div>
    <${AwayGroup} title="Today" requests=${now} today=${today} empty="Everyone is in today." />
    <${AwayGroup} title=${`Next ${AWAY_WINDOW_DAYS} days`} requests=${soon} today=${today} empty="No one plans to be away." />
  </section>`;
}

function AwayGroup({ title, requests, today, empty }) {
  const { state } = useStore();
  const viewerId = currentUserId(state);
  return html`<div class="away-group">
    <h3 class="away-group-title">${title}<span class="panel-count">${requests.length}</span></h3>
    ${requests.length
      ? html`<ul class="item-list">
          ${requests.map((request) => {
            const person = state.peopleById.get(request.personId);
            const when =
              request.start <= today
                ? `Away until ${formatWeekday(request.end)}`
                : `${formatWeekday(request.start)} – ${formatWeekday(request.end)}`;
            return html`<li key=${request.id} class="item item-compact">
              <${Avatar} person=${person} size="sm" />
              <div class="item-main">
                <p class="item-title">${person.name}</p>
                <p class="item-meta">${when}</p>
              </div>
              <${TypePill} type=${displayType(state, request, viewerId)} />
            </li>`;
          })}
        </ul>`
      : html`<p class="away-empty">${empty}</p>`}
  </div>`;
}
