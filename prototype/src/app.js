import { useEffect, useState } from "preact/hooks";
import { html } from "./lib/html.js";
import { navigate, useRoute } from "./lib/router.js";
import { StoreProvider, useStore } from "./state/store.js";
import { Icon } from "./components/Icon.js";
import { RequestDrawer } from "./components/RequestForm.js";
import { Sidebar } from "./components/Sidebar.js";
import { Toasts } from "./components/Toasts.js";
import { Approvals } from "./views/Approvals.js";
import { MyRequests } from "./views/MyRequests.js";
import { Overview } from "./views/Overview.js";
import { TeamCalendar } from "./views/TeamCalendar.js";

const VIEWS = { overview: Overview, calendar: TeamCalendar, requests: MyRequests, approvals: Approvals };
const TITLES = { overview: "Overview", calendar: "Team calendar", requests: "My requests", approvals: "Approvals" };

export function App() {
  return html`<${StoreProvider}><${Shell} /><//>`;
}

function Shell() {
  const { state, actions } = useStore();
  const route = useRoute();
  const [navOpen, setNavOpen] = useState(false);
  const isManager = state.persona === "manager";
  const view = route === "approvals" && !isManager ? "overview" : route;

  // Approvals is for managers only: leave it when switching to the employee view.
  useEffect(() => {
    if (route === "approvals" && !isManager) navigate("overview");
  }, [route, isManager]);

  useEffect(() => {
    document.title = `${TITLES[view]} · Vacation Manager`;
    setNavOpen(false);
    scrollTo(0, 0);
  }, [view]);

  useEffect(() => {
    if (!navOpen) return undefined;
    const onKey = (event) => event.key === "Escape" && setNavOpen(false);
    document.addEventListener("keydown", onKey);
    document.querySelector("#sidebar .nav-link")?.focus();
    return () => document.removeEventListener("keydown", onKey);
  }, [navOpen]);

  if (state.status === "loading") {
    return html`<div class="boot" role="status"><span class="spinner" aria-hidden="true"></span>Loading Vacation Manager…</div>`;
  }
  if (state.status === "error") {
    return html`<div class="boot" role="alert">The demo could not start: ${state.error}</div>`;
  }

  const View = VIEWS[view];
  const skipToContent = (event) => {
    event.preventDefault();
    document.getElementById("main")?.focus();
  };

  return html`
    <a class="skip-link" href="#main" onClick=${skipToContent}>Skip to content</a>
    <div class="shell" inert=${state.drawer.open}>
      <${Sidebar} route=${view} open=${navOpen} onNavigate=${() => setNavOpen(false)} />
      ${navOpen ? html`<div class="nav-backdrop" onClick=${() => setNavOpen(false)}></div>` : null}
      <div class="main">
        <header class="topbar">
          <button class="btn btn-icon" type="button" aria-label="Open navigation" aria-controls="sidebar" aria-expanded=${navOpen} onClick=${() => setNavOpen(true)}>
            <${Icon} name="menu" size=${20} />
          </button>
          <span class="topbar-title">${TITLES[view]}</span>
          <button class="btn btn-primary btn-sm" type="button" onClick=${() => actions.openDrawer()}>
            <${Icon} name="plus" size=${15} strokeWidth=${2.2} />Request
          </button>
        </header>
        <main id="main" class="content" tabindex="-1">
          <${View} key=${`${view}-${state.persona}`} />
        </main>
      </div>
    </div>
    <${RequestDrawer} />
    <${Toasts} />
  `;
}
