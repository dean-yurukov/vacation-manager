import { html } from "../lib/html.js";
import { useStore } from "../state/store.js";
import { currentUserId } from "../state/selectors.js";
import { useRequestForm } from "../state/useRequestForm.js";
import { Icon } from "./Icon.js";
import { Spinner, plural } from "./ui.js";

/** A compact request form on the overview; "Add a note" opens the full drawer. */
export function QuickRequest() {
  const { state, actions } = useStore();
  const userId = currentUserId(state);
  const { values, setField, reset, errors, days, balances, canSubmit, earliest, type } = useRequestForm(state, userId);
  const sending = state.busy.quick === "sending";
  const problem = errors.start || errors.end || errors.dates || errors.balance;
  const balance = balances[balances.length - 1];

  async function submit(event) {
    event.preventDefault();
    if (!canSubmit || sending) return;
    const saved = await actions.submitRequest(
      { typeId: values.typeId, start: values.start, end: values.end, note: "" },
      "quick",
    );
    if (saved) reset();
  }

  return html`<section class="panel quick" aria-labelledby="quick-title">
    <div class="panel-header">
      <h2 class="panel-title" id="quick-title">Quick request</h2>
      <${Icon} name="sparkle" size=${16} class="quick-mark" />
    </div>
    <form class="panel-body quick-form" onSubmit=${submit} noValidate>
      <div class="field">
        <label class="field-label" for="quick-type">Type</label>
        <select id="quick-type" class="select" value=${values.typeId} onChange=${(event) => setField("typeId", event.currentTarget.value)}>
          ${state.leaveTypes.map((option) => html`<option key=${option.id} value=${option.id}>${option.label}</option>`)}
        </select>
      </div>
      <div class="field-row">
        <div class="field">
          <label class="field-label" for="quick-start">From</label>
          <input id="quick-start" class=${`input${errors.start ? " is-invalid" : ""}`} type="date" value=${values.start} min=${earliest} onInput=${(event) => setField("start", event.currentTarget.value)} />
        </div>
        <div class="field">
          <label class="field-label" for="quick-end">To</label>
          <input id="quick-end" class=${`input${errors.end ? " is-invalid" : ""}`} type="date" value=${values.end} min=${values.start || earliest} onInput=${(event) => setField("end", event.currentTarget.value)} />
        </div>
      </div>
      <p class=${`quick-summary${problem ? " is-error" : ""}`} aria-live="polite">
        <${Icon} name=${problem ? "alert" : "calendar"} size=${15} />
        ${problem
          ? html`<span>${problem}</span>`
          : html`<span>
              <strong>${plural(days, "working day")}</strong>
              ${balance ? ` · ${plural(balance.after, `${type.short.toLowerCase()} day`)} left after` : ""}
            </span>`}
      </p>
      <div class="quick-actions">
        <button class="btn btn-default" type="button" onClick=${() => actions.openDrawer({ ...values })}>Add a note…</button>
        <button class="btn btn-primary" type="submit" disabled=${!canSubmit || sending} aria-busy=${sending ? "true" : undefined}>
          ${sending ? html`<${Spinner} />Sending…` : "Send request"}
        </button>
      </div>
    </form>
  </section>`;
}
