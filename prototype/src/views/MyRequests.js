import { useState } from "preact/hooks";
import { html } from "../lib/html.js";
import { formatMonth, formatRange, relativeTime } from "../lib/dates.js";
import { useStore } from "../state/store.js";
import { countByStatus, currentUserId, workingDays } from "../state/selectors.js";
import { SearchField, StatusTabs, TypeSelect } from "../components/filters.js";
import { Icon } from "../components/Icon.js";
import { EmptyState, PageHeader, Spinner, StatusPill, TypeTile, plural } from "../components/ui.js";

function searchText(state, request) {
  const type = state.typesById.get(request.typeId);
  return [type.label, request.note, formatRange(request.start, request.end), formatMonth(request.start), request.status]
    .join(" ")
    .toLowerCase();
}

export function MyRequests() {
  const { state, actions } = useStore();
  const userId = currentUserId(state);
  const [status, setStatus] = useState("all");
  const [typeId, setTypeId] = useState("all");
  const [query, setQuery] = useState("");

  const mine = state.requests.filter((request) => request.personId === userId);
  const counts = countByStatus(mine);
  const needle = query.trim().toLowerCase();
  const visible = mine
    .filter((request) => status === "all" || request.status === status)
    .filter((request) => typeId === "all" || request.typeId === typeId)
    .filter((request) => !needle || searchText(state, request).includes(needle))
    .sort((a, b) => b.start.localeCompare(a.start));
  const filtered = status !== "all" || typeId !== "all" || needle;

  return html`
    <${PageHeader} title="My requests" subtitle="Everything you asked for, newest dates first. You can cancel a request while it is pending.">
      <button class="btn btn-primary" type="button" onClick=${() => actions.openDrawer()}>
        <${Icon} name="plus" size=${16} strokeWidth=${2.2} />Request time off
      </button>
    <//>
    <section class="panel" aria-label="Your requests">
      <${StatusTabs} value=${status} onChange=${setStatus} counts=${counts} options=${["all", "pending", "approved", "rejected"]} />
      <div class="toolbar">
        <${SearchField} value=${query} onInput=${setQuery} placeholder="Search notes, types or months" label="Search your requests" />
        <${TypeSelect} value=${typeId} onChange=${setTypeId} types=${state.leaveTypes} />
        <span class="toolbar-count">${plural(visible.length, "request")}</span>
      </div>
      ${visible.length
        ? html`<ul class="req-list">${visible.map((request) => html`<${MyRequestItem} key=${request.id} request=${request} />`)}</ul>`
        : filtered
          ? html`<${EmptyState} icon="search" title="No requests match" text="Try another status, type or search word." />`
          : html`<${EmptyState} icon="calendar" title="No requests yet" text="Your requests and their answers will be listed here.">
              <button class="btn btn-default btn-sm" type="button" onClick=${() => actions.openDrawer()}>
                <${Icon} name="plus" size=${14} />Request time off
              </button>
            <//>`}
    </section>`;
}

function MyRequestItem({ request }) {
  const { state, actions } = useStore();
  const type = state.typesById.get(request.typeId);
  const decider = request.decidedBy ? state.peopleById.get(request.decidedBy) : null;
  const busy = state.busy[request.id];
  const days = workingDays(request.start, request.end);

  return html`<li class="req">
    <${TypeTile} type=${type} />
    <div class="req-main">
      <p class="req-title">${formatRange(request.start, request.end)}</p>
      <p class="req-meta">${type.label} · ${plural(days, "working day")} · sent ${relativeTime(request.createdAt)}</p>
      ${request.note ? html`<p class="req-note">“${request.note}”</p>` : null}
      ${request.status === "rejected"
        ? html`<p class="req-decision is-rejected">
            <${Icon} name="message" size=${14} />
            <span><strong>${decider?.name ?? "Your manager"}:</strong> ${request.decisionNote || "No reason given."}</span>
          </p>`
        : null}
      ${request.status === "approved" && decider
        ? html`<p class="req-decision">
            <${Icon} name="checkCircle" size=${14} />
            <span>Approved by ${decider.id === request.personId ? "you" : decider.name} ${relativeTime(request.decidedAt)}</span>
          </p>`
        : null}
      ${request.status === "cancelled"
        ? html`<p class="req-decision"><${Icon} name="slash" size=${14} /><span>You cancelled this ${relativeTime(request.cancelledAt ?? request.createdAt)}</span></p>`
        : null}
    </div>
    <div class="req-side">
      <${StatusPill} status=${request.status} />
      ${request.status === "pending"
        ? html`<button class="btn btn-default btn-sm" type="button" disabled=${Boolean(busy)} onClick=${() => actions.cancelRequest(request)}>
            ${busy === "cancelling" ? html`<${Spinner} />Cancelling…` : "Cancel request"}
          </button>`
        : null}
    </div>
  </li>`;
}
