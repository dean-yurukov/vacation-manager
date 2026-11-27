import { useEffect, useRef, useState } from "preact/hooks";
import { html } from "../lib/html.js";
import { formatRange, relativeTime, yearOf } from "../lib/dates.js";
import { useStore } from "../state/store.js";
import {
  balanceFor,
  byStart,
  conflictsFor,
  countByStatus,
  currentUserId,
  firstName,
  managedRequests,
  workingDays,
} from "../state/selectors.js";
import { SearchField, StatusTabs, TypeSelect } from "../components/filters.js";
import { Icon } from "../components/Icon.js";
import { Avatar, EmptyState, PageHeader, Spinner, StatusPill, TypePill, plural } from "../components/ui.js";

const EMPTY = {
  pending: ["checkCircle", "You're all caught up", "New requests from your team will show up here."],
  approved: ["inbox", "Nothing approved yet", "Requests you approve are listed here."],
  rejected: ["inbox", "Nothing rejected", "Requests you reject are listed here with your note."],
  all: ["inbox", "No requests yet", "Your team's requests will show up here."],
};

export function Approvals() {
  const { state } = useStore();
  const userId = currentUserId(state);
  const team = state.teamsById.get(state.peopleById.get(userId).teamId);
  const [status, setStatus] = useState("pending");
  const [typeId, setTypeId] = useState("all");
  const [query, setQuery] = useState("");

  const managed = managedRequests(state, userId).filter((request) => request.status !== "cancelled");
  const counts = countByStatus(managed);
  const needle = query.trim().toLowerCase();
  const visible = managed
    .filter((request) => status === "all" || request.status === status)
    .filter((request) => typeId === "all" || request.typeId === typeId)
    .filter((request) => {
      if (!needle) return true;
      const person = state.peopleById.get(request.personId);
      return `${person.name} ${request.note}`.toLowerCase().includes(needle);
    })
    .sort(status === "pending" ? byStart : (a, b) => b.start.localeCompare(a.start));
  const [icon, title, text] = needle || typeId !== "all" ? ["search", "No requests match", "Try another name or type."] : EMPTY[status];

  return html`
    <${PageHeader}
      title="Approvals"
      subtitle=${`Leave requests from ${team.name}, the team you lead. Approve with one click, or reject with a short note.`}
    />
    <section class="panel" aria-label="Requests to review">
      <${StatusTabs} value=${status} onChange=${setStatus} counts=${counts} options=${["pending", "approved", "rejected", "all"]} />
      <div class="toolbar">
        <${SearchField} value=${query} onInput=${setQuery} placeholder="Search by name or note" label="Search requests" />
        <${TypeSelect} value=${typeId} onChange=${setTypeId} types=${state.leaveTypes} />
        <span class="toolbar-count">${plural(visible.length, "request")}</span>
      </div>
      ${visible.length
        ? html`<ul class="req-list">${visible.map((request) => html`<${ApprovalItem} key=${request.id} request=${request} />`)}</ul>`
        : html`<${EmptyState} icon=${icon} title=${title} text=${text} />`}
    </section>`;
}

function ApprovalItem({ request }) {
  const { state, actions } = useStore();
  const [rejecting, setRejecting] = useState(false);
  const [reason, setReason] = useState("");
  const reasonField = useRef(null);

  useEffect(() => {
    if (rejecting) reasonField.current?.focus();
  }, [rejecting]);

  const viewerId = currentUserId(state);
  const person = state.peopleById.get(request.personId);
  const type = state.typesById.get(request.typeId);
  const days = workingDays(request.start, request.end);
  const busy = state.busy[request.id];
  const pending = request.status === "pending";
  const conflicts = pending ? conflictsFor(state, request) : [];
  const balance = pending && type.tracked ? balanceFor(state.requests, person.id, type.id, yearOf(request.start)) : null;
  const decider = request.decidedBy ? state.peopleById.get(request.decidedBy) : null;

  function confirmReject(event) {
    event.preventDefault();
    actions.decide(request, "rejected", reason.trim());
  }

  return html`<li class=${`req req-approval${rejecting ? " is-rejecting" : ""}`}>
    <${Avatar} person=${person} size="lg" />
    <div class="req-main">
      <p class="req-title">${person.name}<span class="req-aside">${person.title}</span></p>
      <p class="req-meta req-meta-row">
        <${TypePill} type=${type} />
        <span><strong class="req-dates">${formatRange(request.start, request.end)}</strong> · ${plural(days, "working day")} · sent ${relativeTime(request.createdAt)}</span>
      </p>
      ${request.note ? html`<p class="req-note">“${request.note}”</p>` : null}

      ${pending
        ? html`<ul class="req-hints">
            ${balance
              ? html`<li class=${balance.available < 0 ? "is-warning" : ""}>
                  <${Icon} name=${type.icon} size=${14} />${plural(balance.available, `${type.short.toLowerCase()} day`)} left in ${balance.year} if approved
                </li>`
              : null}
            ${conflicts.length
              ? html`<li class="is-warning">
                  <${Icon} name="users" size=${14} />
                  Also away: ${conflicts
                    .map((other) => `${state.peopleById.get(other.personId).name} (${formatRange(other.start, other.end)}${other.status === "pending" ? ", pending" : ""})`)
                    .join("; ")}
                </li>`
              : html`<li class="is-ok"><${Icon} name="checkCircle" size=${14} />No one else from the team is away then</li>`}
          </ul>`
        : null}

      ${request.status === "rejected"
        ? html`<p class="req-decision is-rejected">
            <${Icon} name="message" size=${14} />
            <span>${request.decisionNote ? html`<strong>Your note:</strong> ${request.decisionNote}` : "Rejected without a note."}</span>
          </p>`
        : null}
      ${request.status === "approved"
        ? html`<p class="req-decision">
            <${Icon} name="checkCircle" size=${14} />
            <span>Approved by ${decider?.id === viewerId ? "you" : decider?.name} ${relativeTime(request.decidedAt)}</span>
          </p>`
        : null}

      ${rejecting
        ? html`<form class="reject-form" onSubmit=${confirmReject}>
            <label class="field-label" for=${`reason-${request.id}`}>
              Note for ${firstName(person)} <span class="field-optional">optional</span>
            </label>
            <textarea
              ref=${reasonField}
              id=${`reason-${request.id}`}
              class="textarea"
              rows="2"
              maxLength="300"
              value=${reason}
              placeholder="For example: we need full cover during the release."
              onInput=${(event) => setReason(event.currentTarget.value)}
            ></textarea>
            <div class="reject-actions">
              <button class="btn btn-default btn-sm" type="button" onClick=${() => setRejecting(false)}>Keep pending</button>
              <button class="btn btn-danger btn-sm" type="submit" disabled=${Boolean(busy)}>
                ${busy === "rejected" ? html`<${Spinner} />Rejecting…` : "Reject request"}
              </button>
            </div>
          </form>`
        : null}
    </div>
    <div class="req-side">
      <${StatusPill} status=${request.status} />
      ${pending && !rejecting
        ? html`<div class="req-actions">
            <button class="btn btn-danger-soft btn-sm" type="button" disabled=${Boolean(busy)} onClick=${() => setRejecting(true)}>Reject</button>
            <button class="btn btn-success btn-sm" type="button" disabled=${Boolean(busy)} onClick=${() => actions.decide(request, "approved")}>
              ${busy === "approved" ? html`<${Spinner} />` : html`<${Icon} name="check" size=${14} strokeWidth=${2.4} />`}Approve
            </button>
          </div>`
        : null}
    </div>
  </li>`;
}
