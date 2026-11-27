import { useEffect, useRef } from "preact/hooks";
import { html } from "../lib/html.js";

const FOCUSABLE =
  'a[href], button:not([disabled]), input:not([disabled]):not([type="hidden"]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])';

function trapFocus(event, container) {
  const items = [...container.querySelectorAll(FOCUSABLE)].filter((item) => item.offsetParent !== null);
  if (!items.length) return;
  const first = items[0];
  const last = items[items.length - 1];
  if (event.shiftKey && document.activeElement === first) {
    event.preventDefault();
    last.focus();
  } else if (!event.shiftKey && document.activeElement === last) {
    event.preventDefault();
    first.focus();
  }
}

/**
 * A side panel that slides in from the right (a bottom sheet on phones).
 * It traps focus, closes on Escape or a backdrop click, and gives focus
 * back to whatever opened it.
 */
export function Drawer({ open, onClose, labelledBy, children }) {
  const panel = useRef(null);
  const onCloseRef = useRef(onClose);
  onCloseRef.current = onClose;

  useEffect(() => {
    if (!open) return undefined;
    const opener = document.activeElement;
    const focusTimer = requestAnimationFrame(() => {
      const target = panel.current?.querySelector("[data-autofocus]") ?? panel.current?.querySelector(FOCUSABLE);
      target?.focus();
    });
    const onKey = (event) => {
      if (event.key === "Escape") {
        event.preventDefault();
        onCloseRef.current();
      } else if (event.key === "Tab" && panel.current) {
        trapFocus(event, panel.current);
      }
    };
    document.addEventListener("keydown", onKey);
    return () => {
      cancelAnimationFrame(focusTimer);
      document.removeEventListener("keydown", onKey);
      if (opener instanceof HTMLElement && opener.isConnected) opener.focus();
    };
  }, [open]);

  return html`<div class=${`drawer-layer${open ? " is-open" : ""}`} inert=${!open}>
    <div class="drawer-backdrop" onClick=${onClose}></div>
    <section ref=${panel} class="drawer" role="dialog" aria-modal="true" aria-labelledby=${labelledBy}>
      ${children}
    </section>
  </div>`;
}
