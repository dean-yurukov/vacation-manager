import { html } from "../lib/html.js";

/** Inline 24×24 stroke icons; each entry returns fresh SVG children. */
const PATHS = {
  home: () => html`<path d="M3 10.5 12 3l9 7.5" /><path d="M5 9.5V20a1 1 0 0 0 1 1h4v-6h4v6h4a1 1 0 0 0 1-1V9.5" />`,
  calendar: () => html`<rect x="3" y="4.5" width="18" height="16.5" rx="2" /><path d="M8 2.5v4M16 2.5v4M3 10h18" />`,
  list: () => html`<path d="M9 6h11M9 12h11M9 18h11" /><path d="M4.5 6h.01M4.5 12h.01M4.5 18h.01" />`,
  inbox: () =>
    html`<path d="M22 12h-6l-2 3h-4l-2-3H2" /><path d="M5.45 5.11 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z" />`,
  plus: () => html`<path d="M12 5v14M5 12h14" />`,
  check: () => html`<path d="M20 6 9 17l-5-5" />`,
  x: () => html`<path d="M18 6 6 18M6 6l12 12" />`,
  clock: () => html`<circle cx="12" cy="12" r="9" /><path d="M12 7v5l3 2" />`,
  slash: () => html`<circle cx="12" cy="12" r="9" /><path d="m5.7 5.7 12.6 12.6" />`,
  search: () => html`<circle cx="11" cy="11" r="7" /><path d="m20 20-3.5-3.5" />`,
  chevronLeft: () => html`<path d="m15 18-6-6 6-6" />`,
  chevronRight: () => html`<path d="m9 18 6-6-6-6" />`,
  arrowRight: () => html`<path d="M5 12h14M13 6l6 6-6 6" />`,
  sun: () =>
    html`<circle cx="12" cy="12" r="4" /><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41" />`,
  moon: () => html`<path d="M20.5 14.5A8.5 8.5 0 0 1 9.5 3.5a8.5 8.5 0 1 0 11 11z" />`,
  menu: () => html`<path d="M4 6h16M4 12h16M4 18h16" />`,
  plane: () =>
    html`<path d="M17.8 19.2 16 11l3.5-3.5C21 6 21.5 4 21 3c-1-.5-3 0-4.5 1.5L13 8 4.8 6.2c-.5-.1-.9.1-1.1.5l-.3.5c-.2.5-.1 1 .3 1.3L9 12l-2 3H4l-1 1 3 2 2 3 1-1v-3l3-2 3.5 5.3c.3.4.8.5 1.3.3l.5-.2c.4-.3.6-.7.5-1.2z" />`,
  thermometer: () => html`<path d="M14 4v10.54a4 4 0 1 1-4 0V4a2 2 0 0 1 4 0Z" />`,
  wallet: () =>
    html`<path d="M19 7V4a1 1 0 0 0-1-1H5a2 2 0 0 0 0 4h15a1 1 0 0 1 1 1v4h-3a2 2 0 0 0 0 4h3a1 1 0 0 0 1-1v-2a1 1 0 0 0-1-1" /><path d="M3 5v14a2 2 0 0 0 2 2h15a1 1 0 0 0 1-1v-4" />`,
  laptop: () => html`<rect x="4" y="5" width="16" height="11" rx="1.5" /><path d="M2 20h20" />`,
  users: () =>
    html`<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2" /><circle cx="9" cy="7" r="4" /><path d="M22 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75" />`,
  alert: () =>
    html`<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z" /><path d="M12 9v4M12 17h.01" />`,
  info: () => html`<circle cx="12" cy="12" r="9" /><path d="M12 16v-4.5M12 8h.01" />`,
  checkCircle: () => html`<circle cx="12" cy="12" r="9" /><path d="m8.5 12.5 2.5 2.5 4.5-5" />`,
  refresh: () =>
    html`<path d="M3 12a9 9 0 0 1 15.36-6.36L21 8" /><path d="M21 3v5h-5" /><path d="M21 12a9 9 0 0 1-15.36 6.36L3 16" /><path d="M8 16H3v5" />`,
  message: () => html`<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" />`,
  grid: () =>
    html`<rect x="3.5" y="3.5" width="7" height="7" rx="1.2" /><rect x="13.5" y="3.5" width="7" height="7" rx="1.2" /><rect x="3.5" y="13.5" width="7" height="7" rx="1.2" /><rect x="13.5" y="13.5" width="7" height="7" rx="1.2" />`,
  rows: () => html`<path d="M3 6h8M15 6h6M3 12h12M19 12h2M3 18h4M11 18h10" />`,
  sparkle: () => html`<path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8z" />`,
};

export function Icon({ name, size = 18, strokeWidth = 1.8, class: className = "" }) {
  const draw = PATHS[name] ?? PATHS.info;
  return html`<svg
    class=${`icon ${className}`.trim()}
    width=${size}
    height=${size}
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    stroke-width=${strokeWidth}
    stroke-linecap="round"
    stroke-linejoin="round"
    aria-hidden="true"
    focusable="false"
  >${draw()}</svg>`;
}
