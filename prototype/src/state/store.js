import { createContext } from "preact";
import { useContext, useEffect, useMemo, useReducer, useRef } from "preact/hooks";
import { html } from "../lib/html.js";
import { api } from "../data/api.js";
import { PERSONAS } from "../data/mock.js";
import { formatRange } from "../lib/dates.js";

/**
 * One store for the whole prototype: data from the API plus UI state
 * (persona, theme, request drawer, toasts). Components read it with
 * useStore() and change it only through the returned actions.
 */

const StoreContext = createContext(null);
const PREF_PREFIX = "vm-proto:";

function readPref(key, fallback) {
  try {
    return localStorage.getItem(PREF_PREFIX + key) ?? fallback;
  } catch {
    return fallback;
  }
}

function writePref(key, value) {
  try {
    localStorage.setItem(PREF_PREFIX + key, value);
  } catch {
    // Preferences are a convenience; ignore blocked storage.
  }
}

const indexById = (items) => new Map(items.map((item) => [item.id, item]));

function initialState() {
  return {
    status: "loading",
    error: null,
    people: [],
    teams: [],
    leaveTypes: [],
    requests: [],
    peopleById: new Map(),
    teamsById: new Map(),
    typesById: new Map(),
    persona: readPref("persona", "employee") === "manager" ? "manager" : "employee",
    theme: readPref("theme", "light") === "dark" ? "dark" : "light",
    drawer: { open: false, prefill: null, key: 0 },
    toasts: [],
    busy: {},
  };
}

function reducer(state, action) {
  switch (action.type) {
    case "loaded": {
      const { people, teams, leaveTypes, requests } = action.data;
      return {
        ...state,
        status: "ready",
        people,
        teams,
        leaveTypes,
        requests,
        peopleById: indexById(people),
        teamsById: indexById(teams),
        typesById: indexById(leaveTypes),
      };
    }
    case "failed":
      return { ...state, status: "error", error: action.error };
    case "persona":
      return { ...state, persona: action.persona };
    case "theme":
      return { ...state, theme: action.theme };
    case "drawer/open":
      return { ...state, drawer: { open: true, prefill: action.prefill ?? null, key: state.drawer.key + 1 } };
    case "drawer/close":
      return { ...state, drawer: { ...state.drawer, open: false } };
    case "request/save": {
      const exists = state.requests.some((item) => item.id === action.request.id);
      const requests = exists
        ? state.requests.map((item) => (item.id === action.request.id ? action.request : item))
        : [...state.requests, action.request];
      return { ...state, requests };
    }
    case "requests/replace":
      return { ...state, requests: action.requests };
    case "busy": {
      const busy = { ...state.busy };
      if (action.value) busy[action.id] = action.value;
      else delete busy[action.id];
      return { ...state, busy };
    }
    case "toast/add":
      return { ...state, toasts: [...state.toasts.slice(-3), action.toast] };
    case "toast/remove":
      return { ...state, toasts: state.toasts.filter((toast) => toast.id !== action.id) };
    default:
      return state;
  }
}

let toastSequence = 0;

function createActions(dispatch, getState) {
  const userId = () => PERSONAS[getState().persona];
  const nameOf = (id) => getState().peopleById.get(id)?.name ?? "Someone";

  function notify({ tone = "success", title, message = "", action = null, duration }) {
    const id = ++toastSequence;
    dispatch({
      type: "toast/add",
      toast: { id, tone, title, message, action, duration: duration ?? (action ? 8000 : 5000) },
    });
    return id;
  }

  /** Run an API call while marking ``key`` as busy; failures become an error toast. */
  async function run(key, label, task) {
    dispatch({ type: "busy", id: key, value: label });
    try {
      return await task();
    } catch (error) {
      notify({ tone: "danger", title: "That didn't work", message: error.message });
      return null;
    } finally {
      dispatch({ type: "busy", id: key, value: null });
    }
  }

  async function restore(snapshot, title) {
    const saved = await run(snapshot.id, "restoring", () => api.restoreRequest(snapshot));
    if (saved) {
      dispatch({ type: "request/save", request: saved });
      notify({ tone: "info", title, duration: 3000 });
    }
  }

  return {
    notify,

    dismissToast(id) {
      dispatch({ type: "toast/remove", id });
    },

    setPersona(persona) {
      dispatch({ type: "persona", persona });
      notify({
        tone: "info",
        title: `Viewing as ${nameOf(PERSONAS[persona])}`,
        message: persona === "manager" ? "Manager view: Approvals is now in the sidebar." : "Employee view.",
        duration: 3500,
      });
    },

    toggleTheme() {
      dispatch({ type: "theme", theme: getState().theme === "dark" ? "light" : "dark" });
    },

    openDrawer(prefill) {
      dispatch({ type: "drawer/open", prefill });
    },

    closeDrawer() {
      dispatch({ type: "drawer/close" });
    },

    async submitRequest(values, busyKey = "new") {
      const request = await run(busyKey, "sending", () => api.createRequest({ ...values, personId: userId() }));
      if (!request) return null;
      dispatch({ type: "request/save", request });
      const managerId = getState().peopleById.get(request.personId)?.managerId;
      notify({
        title: "Request sent",
        message: `${formatRange(request.start, request.end)}. ${managerId ? `${nameOf(managerId)} will review it.` : ""}`.trim(),
      });
      return request;
    },

    async cancelRequest(request) {
      const saved = await run(request.id, "cancelling", () => api.cancelRequest(request.id, userId()));
      if (!saved) return;
      dispatch({ type: "request/save", request: saved });
      notify({
        tone: "neutral",
        title: "Request cancelled",
        message: formatRange(saved.start, saved.end),
        action: { label: "Undo", run: () => restore(request, "Request restored") },
      });
    },

    async decide(request, decision, note = "") {
      const saved = await run(request.id, decision, () =>
        api.decideRequest(request.id, { decision, note, deciderId: userId() }),
      );
      if (!saved) return;
      dispatch({ type: "request/save", request: saved });
      notify({
        tone: decision === "approved" ? "success" : "neutral",
        title: decision === "approved" ? "Request approved" : "Request rejected",
        message: `${nameOf(saved.personId)} · ${formatRange(saved.start, saved.end)}`,
        action: { label: "Undo", run: () => restore(request, "Decision undone") },
      });
    },

    async resetDemo() {
      const requests = await run("reset", "resetting", () => api.reset());
      if (requests) {
        dispatch({ type: "requests/replace", requests });
        notify({ tone: "info", title: "Demo data reset", duration: 3000 });
      }
    },
  };
}

export function StoreProvider({ children }) {
  const [state, dispatch] = useReducer(reducer, undefined, initialState);
  const stateRef = useRef(state);
  stateRef.current = state;

  useEffect(() => {
    api.bootstrap().then(
      (data) => dispatch({ type: "loaded", data }),
      (error) => dispatch({ type: "failed", error: error.message }),
    );
  }, []);

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", state.theme);
    writePref("theme", state.theme);
  }, [state.theme]);

  useEffect(() => writePref("persona", state.persona), [state.persona]);

  const actions = useMemo(() => createActions(dispatch, () => stateRef.current), []);
  const value = useMemo(() => ({ state, actions }), [state, actions]);
  return html`<${StoreContext.Provider} value=${value}>${children}<//>`;
}

export const useStore = () => useContext(StoreContext);
