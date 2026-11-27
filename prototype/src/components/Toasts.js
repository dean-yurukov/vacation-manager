import { useEffect, useState } from "preact/hooks";
import { html } from "../lib/html.js";
import { useStore } from "../state/store.js";
import { Icon } from "./Icon.js";

const TONE_ICONS = { success: "checkCircle", info: "info", neutral: "info", danger: "alert" };

/** Short-lived feedback in the corner; hovering or focusing a toast pauses its timer. */
export function Toasts() {
  const { state, actions } = useStore();
  return html`<section class="toasts" aria-label="Notifications">
    <div class="toast-stack" role="status" aria-live="polite">
      ${state.toasts.map(
        (toast) => html`<${Toast} key=${toast.id} toast=${toast} onDismiss=${() => actions.dismissToast(toast.id)} />`,
      )}
    </div>
  </section>`;
}

function Toast({ toast, onDismiss }) {
  const [paused, setPaused] = useState(false);

  useEffect(() => {
    if (paused) return undefined;
    const timer = setTimeout(onDismiss, toast.duration);
    return () => clearTimeout(timer);
  }, [paused]);

  return html`<div
    class=${`toast toast-${toast.tone}`}
    onMouseEnter=${() => setPaused(true)}
    onMouseLeave=${() => setPaused(false)}
    onfocusin=${() => setPaused(true)}
    onfocusout=${() => setPaused(false)}
  >
    <${Icon} name=${TONE_ICONS[toast.tone] ?? "info"} size=${18} class="toast-icon" />
    <div class="toast-body">
      <p class="toast-title">${toast.title}</p>
      ${toast.message ? html`<p class="toast-text">${toast.message}</p>` : null}
    </div>
    ${toast.action
      ? html`<button
          class="toast-action"
          type="button"
          onClick=${() => {
            toast.action.run();
            onDismiss();
          }}
        >${toast.action.label}</button>`
      : null}
    <button class="btn btn-icon btn-sm toast-close" type="button" aria-label="Dismiss notification" onClick=${onDismiss}>
      <${Icon} name="x" size=${15} />
    </button>
  </div>`;
}
