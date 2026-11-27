import { html } from "../lib/html.js";
import { Icon } from "./Icon.js";

/** Small building blocks used across the views. */

export const plural = (count, word, pluralWord = `${word}s`) => `${count} ${count === 1 ? word : pluralWord}`;

const initials = (name) =>
  name
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0])
    .join("")
    .toUpperCase();

const toneOf = (id) => [...id].reduce((sum, char) => sum + char.charCodeAt(0), 0) % 6;

export function Avatar({ person, size = "md" }) {
  return html`<span class=${`avatar avatar-${size} tone-${toneOf(person.id)}`} aria-hidden="true">${initials(person.name)}</span>`;
}

const STATUS = {
  pending: { label: "Pending", icon: "clock" },
  approved: { label: "Approved", icon: "check" },
  rejected: { label: "Rejected", icon: "x" },
  cancelled: { label: "Cancelled", icon: "slash" },
};

export function StatusPill({ status }) {
  const meta = STATUS[status];
  return html`<span class=${`pill pill-${status}`}><${Icon} name=${meta.icon} size=${12} strokeWidth=${2.6} />${meta.label}</span>`;
}

export function TypePill({ type }) {
  return html`<span class=${`pill pill-type is-${type.id}`}><span class="pill-dot" aria-hidden="true"></span>${type.short}</span>`;
}

export function TypeTile({ type, size = 18 }) {
  return html`<span class=${`type-tile is-${type.id}`} aria-hidden="true"><${Icon} name=${type.icon} size=${size} /></span>`;
}

export function EmptyState({ icon = "inbox", title, text, children }) {
  return html`<div class="empty">
    <span class="empty-icon" aria-hidden="true"><${Icon} name=${icon} size=${20} /></span>
    <p class="empty-title">${title}</p>
    ${text ? html`<p class="empty-text">${text}</p>` : null}
    ${children}
  </div>`;
}

export function PageHeader({ eyebrow, title, subtitle, meta, children }) {
  return html`<header class="page-header">
    <div class="page-heading">
      ${eyebrow ? html`<p class="page-eyebrow">${eyebrow}</p>` : null}
      <h1 class="page-title">${title}</h1>
      ${subtitle ? html`<p class="page-subtitle">${subtitle}</p>` : null}
      ${meta}
    </div>
    ${children ? html`<div class="page-actions">${children}</div>` : null}
  </header>`;
}

const NOTICE_ICONS = { info: "info", warning: "alert", danger: "alert", success: "checkCircle" };

export function Notice({ tone = "info", children }) {
  return html`<div class=${`notice notice-${tone}`} role=${tone === "danger" ? "alert" : undefined}>
    <${Icon} name=${NOTICE_ICONS[tone]} size=${16} />
    <div class="notice-text">${children}</div>
  </div>`;
}

export const Spinner = () => html`<span class="spinner" aria-hidden="true"></span>`;
