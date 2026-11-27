import { html } from "../lib/html.js";
import { useStore } from "../state/store.js";
import { balanceFor, currentUserId, firstName } from "../state/selectors.js";
import { NOTE_LIMIT, SICK_BACKDATE_DAYS, useRequestForm } from "../state/useRequestForm.js";
import { formatRange, formatWeekday, todayISO, yearOf } from "../lib/dates.js";
import { BalanceMeter } from "./BalanceMeter.js";
import { Drawer } from "./Drawer.js";
import { Icon } from "./Icon.js";
import { Notice, Spinner, TypeTile, plural } from "./ui.js";

export function RequestDrawer() {
  const { state, actions } = useStore();
  const { open, prefill, key } = state.drawer;
  return html`<${Drawer} open=${open} onClose=${actions.closeDrawer} labelledBy="request-title">
    ${state.status === "ready" ? html`<${RequestForm} key=${key} prefill=${prefill} onClose=${actions.closeDrawer} />` : null}
  <//>`;
}

function typeHint(state, userId, type, year) {
  if (type.tracked) {
    const { available } = balanceFor(state.requests, userId, type.id, year);
    return `${plural(available, "day")} left in ${year}`;
  }
  return type.id === "sick" ? `Can start up to ${SICK_BACKDATE_DAYS} days ago` : "Not paid, no limit";
}

function RequestForm({ prefill, onClose }) {
  const { state, actions } = useStore();
  const userId = currentUserId(state);
  const user = state.peopleById.get(userId);
  const approver = user.managerId ? state.peopleById.get(user.managerId) : null;
  const form = useRequestForm(state, userId, prefill);
  const { values, setField, errors, breakdown, days, balances, coverage, canSubmit, earliest, type } = form;
  const sending = state.busy.drawer === "sending";
  const year = yearOf(values.start || todayISO());

  async function submit(event) {
    event.preventDefault();
    if (!canSubmit || sending) return;
    const saved = await actions.submitRequest(
      { typeId: values.typeId, start: values.start, end: values.end, note: values.note.trim() },
      "drawer",
    );
    if (saved) onClose();
  }

  return html`<form class="drawer-form" onSubmit=${submit} noValidate>
    <header class="drawer-header">
      <div>
        <h2 class="drawer-title" id="request-title">Request time off</h2>
        <p class="drawer-sub">
          ${approver ? html`Goes to <strong>${approver.name}</strong> for approval.` : "You approve your own requests."}
        </p>
      </div>
      <button class="btn btn-icon" type="button" aria-label="Close" onClick=${onClose}><${Icon} name="x" size=${18} /></button>
    </header>

    <div class="drawer-body">
      <fieldset class="field">
        <legend class="field-label">Type</legend>
        <div class="option-grid">
          ${state.leaveTypes.map(
            (option) => html`<label key=${option.id} class=${`option${values.typeId === option.id ? " is-checked" : ""}`}>
              <input
                class="visually-hidden"
                type="radio"
                name="request-type"
                value=${option.id}
                checked=${values.typeId === option.id}
                data-autofocus=${values.typeId === option.id ? "" : undefined}
                onChange=${() => setField("typeId", option.id)}
              />
              <${TypeTile} type=${option} size=${17} />
              <span class="option-text">
                <span class="option-title">${option.label}</span>
                <span class="option-hint">${typeHint(state, userId, option, year)}</span>
              </span>
            </label>`,
          )}
        </div>
      </fieldset>

      <div class="field-row">
        <${DateField} id="request-start" label="From" value=${values.start} min=${earliest} error=${errors.start} onChange=${(value) => setField("start", value)} />
        <${DateField} id="request-end" label="To" value=${values.end} min=${values.start || earliest} error=${errors.end} onChange=${(value) => setField("end", value)} />
      </div>

      <${DaySummary} breakdown=${breakdown} days=${days} start=${values.start} end=${values.end} />
      ${errors.dates ? html`<${Notice} tone="danger">${errors.dates}<//>` : null}
      ${balances.map((balance) => html`<${BalanceCheck} key=${balance.year} balance=${balance} type=${type} />`)}
      ${errors.balance ? html`<${Notice} tone="danger">${errors.balance}<//>` : null}
      ${coverage.length
        ? html`<${Notice} tone="info">${`Also away from your team then: ${coverage
            .map((other) => `${state.peopleById.get(other.personId).name} (${formatRange(other.start, other.end)}, ${other.status})`)
            .join("; ")}.`}<//>`
        : null}

      <div class="field">
        <label class="field-label" for="request-note">Note <span class="field-optional">optional</span></label>
        <textarea
          id="request-note"
          class=${`textarea${errors.note ? " is-invalid" : ""}`}
          rows="3"
          value=${values.note}
          placeholder=${approver ? `Anything ${firstName(approver)} should know` : "Anything worth noting"}
          onInput=${(event) => setField("note", event.currentTarget.value)}
        ></textarea>
        <div class="field-foot">
          ${errors.note ? html`<p class="field-error">${errors.note}</p>` : html`<span></span>`}
          <span class=${`char-count${values.note.length > NOTE_LIMIT ? " is-over" : ""}`}>${values.note.length}/${NOTE_LIMIT}</span>
        </div>
      </div>
    </div>

    <footer class="drawer-footer">
      <button class="btn btn-default" type="button" onClick=${onClose}>Cancel</button>
      <button class="btn btn-primary" type="submit" disabled=${!canSubmit || sending} aria-busy=${sending ? "true" : undefined}>
        ${sending ? html`<${Spinner} />Sending…` : days ? `Send request · ${plural(days, "day")}` : "Send request"}
      </button>
    </footer>
  </form>`;
}

function DateField({ id, label, value, min, error, onChange }) {
  return html`<div class="field">
    <label class="field-label" for=${id}>${label}</label>
    <input
      id=${id}
      class=${`input${error ? " is-invalid" : ""}`}
      type="date"
      value=${value}
      min=${min}
      aria-invalid=${error ? "true" : undefined}
      aria-describedby=${error ? `${id}-error` : undefined}
      onInput=${(event) => onChange(event.currentTarget.value)}
    />
    ${error ? html`<p class="field-error" id=${`${id}-error`}>${error}</p>` : null}
  </div>`;
}

function DaySummary({ breakdown, days, start, end }) {
  if (!breakdown) return null;
  const skipped = [];
  if (breakdown.weekends) skipped.push(plural(breakdown.weekends, "weekend day"));
  if (breakdown.holidays.length) {
    skipped.push(`${plural(breakdown.holidays.length, "holiday")} (${breakdown.holidays.map((day) => day.name).join(", ")})`);
  }
  return html`<div class=${`day-summary${days ? "" : " is-empty"}`} aria-live="polite">
    <div class="day-summary-count"><strong>${days}</strong><span>working ${days === 1 ? "day" : "days"}</span></div>
    <div class="day-summary-text">
      <span>${start === end ? formatWeekday(start) : `${formatWeekday(start)} – ${formatWeekday(end)}`}</span>
      ${skipped.length ? html`<span class="day-summary-skip">Not counted: ${skipped.join(" and ")}</span>` : null}
    </div>
  </div>`;
}

function BalanceCheck({ balance, type }) {
  const over = balance.after < 0;
  return html`<div class=${`balance-check${over ? " is-over" : ""}`}>
    <div class="balance-check-head">
      <span>${type.label}, ${balance.year}</span>
      <span>
        <strong>${balance.available}</strong> left
        <${Icon} name="arrowRight" size=${13} />
        <strong>${Math.max(balance.after, 0)}</strong> after this
      </span>
    </div>
    <${BalanceMeter}
      balance=${balance}
      extra=${balance.needed}
      size="sm"
      label=${`${balance.available} of ${balance.allowance} days left; this request uses ${balance.needed}`}
    />
  </div>`;
}
