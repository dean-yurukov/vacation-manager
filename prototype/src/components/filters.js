import { html } from "../lib/html.js";
import { Icon } from "./Icon.js";

const STATUS_LABELS = { all: "All", pending: "Pending", approved: "Approved", rejected: "Rejected" };

export function StatusTabs({ value, onChange, counts, options }) {
  return html`<div class="tabs" role="group" aria-label="Filter by status">
    ${options.map(
      (option) => html`<button
        key=${option}
        type="button"
        class=${`tab${value === option ? " is-active" : ""}`}
        aria-pressed=${value === option}
        onClick=${() => onChange(option)}
      >
        ${STATUS_LABELS[option]}<span class="tab-count">${counts[option] ?? 0}</span>
      </button>`,
    )}
  </div>`;
}

export function SearchField({ value, onInput, placeholder, label = "Search" }) {
  return html`<label class="search">
    <span class="visually-hidden">${label}</span>
    <${Icon} name="search" size=${16} />
    <input type="search" value=${value} placeholder=${placeholder} onInput=${(event) => onInput(event.currentTarget.value)} />
  </label>`;
}

export function TypeSelect({ value, onChange, types, label = "Type of leave" }) {
  return html`<label class="select-field">
    <span class="visually-hidden">${label}</span>
    <select class="select select-sm" value=${value} onChange=${(event) => onChange(event.currentTarget.value)}>
      <option value="all">All types</option>
      ${types.map((type) => html`<option key=${type.id} value=${type.id}>${type.label}</option>`)}
    </select>
  </label>`;
}
