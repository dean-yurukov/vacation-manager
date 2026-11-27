import { html } from "../lib/html.js";
import { href } from "../lib/router.js";
import { useStore } from "../state/store.js";
import { currentUserId, managedRequests } from "../state/selectors.js";
import { Icon } from "./Icon.js";
import { Avatar } from "./ui.js";

export function Sidebar({ route, open, onNavigate }) {
  const { state, actions } = useStore();
  const userId = currentUserId(state);
  const isManager = state.persona === "manager";
  const waiting = isManager ? managedRequests(state, userId).filter((request) => request.status === "pending").length : 0;

  const links = [
    { route: "overview", label: "Overview", icon: "home" },
    { route: "calendar", label: "Team calendar", icon: "calendar" },
    { route: "requests", label: "My requests", icon: "list" },
  ];
  if (isManager) links.push({ route: "approvals", label: "Approvals", icon: "inbox", count: waiting });

  function resetDemo() {
    if (confirm("Reset the demo? All requests go back to the original sample data.")) actions.resetDemo();
  }

  return html`<aside id="sidebar" class=${`sidebar${open ? " is-open" : ""}`} aria-label="Sidebar">
    <a class="brand" href=${href("overview")} onClick=${onNavigate}>
      <span class="brand-mark" aria-hidden="true"><${Icon} name="sun" size=${17} strokeWidth=${2.2} /></span>
      <span class="brand-name">Vacation Manager</span>
    </a>

    <button
      class="btn btn-primary btn-block"
      type="button"
      onClick=${() => {
        onNavigate?.();
        actions.openDrawer();
      }}
    >
      <${Icon} name="plus" size=${16} strokeWidth=${2.2} />Request time off
    </button>

    <nav class="nav" aria-label="Main">
      ${links.map(
        (link) => html`<a
          key=${link.route}
          class=${`nav-link${route === link.route ? " is-active" : ""}`}
          href=${href(link.route)}
          aria-current=${route === link.route ? "page" : undefined}
          onClick=${onNavigate}
        >
          <${Icon} name=${link.icon} size=${18} />
          <span>${link.label}</span>
          ${link.count ? html`<span class="nav-count">${link.count}<span class="visually-hidden"> waiting</span></span>` : null}
        </a>`,
      )}
    </nav>

    <div class="sidebar-spacer"></div>
    <${ViewSwitcher} />

    <div class="sidebar-footer">
      <${ThemeToggle} />
      <button class="btn btn-quiet btn-sm" type="button" onClick=${resetDemo}><${Icon} name="refresh" size=${15} />Reset demo</button>
    </div>
  </aside>`;
}

function ViewSwitcher() {
  const { state, actions } = useStore();
  const user = state.peopleById.get(currentUserId(state));
  const team = state.teamsById.get(user.teamId);
  return html`<section class="persona" aria-labelledby="persona-label">
    <p class="persona-label" id="persona-label">Viewing as</p>
    <div class="segmented segmented-block" role="group" aria-labelledby="persona-label">
      ${["employee", "manager"].map(
        (persona) => html`<button
          key=${persona}
          type="button"
          class=${state.persona === persona ? "is-active" : ""}
          aria-pressed=${state.persona === persona}
          onClick=${() => state.persona !== persona && actions.setPersona(persona)}
        >${persona === "employee" ? "Employee" : "Manager"}</button>`,
      )}
    </div>
    <div class="persona-person">
      <${Avatar} person=${user} size="sm" />
      <span class="persona-text">
        <span class="persona-name">${user.name}</span>
        <span class="persona-role">${user.title} · ${team.name}</span>
      </span>
    </div>
  </section>`;
}

function ThemeToggle() {
  const { state, actions } = useStore();
  const dark = state.theme === "dark";
  return html`<button class="btn btn-quiet btn-sm" type="button" role="switch" aria-checked=${dark} onClick=${actions.toggleTheme}>
    <${Icon} name=${dark ? "sun" : "moon"} size=${15} />Dark mode
  </button>`;
}
