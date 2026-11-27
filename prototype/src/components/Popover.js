import { useEffect, useLayoutEffect, useRef, useState } from "preact/hooks";
import { html } from "../lib/html.js";

const GAP = 8;
const MARGIN = 12;

/**
 * A small floating panel next to the element that opened it. Closes on
 * Escape, outside click, scroll or resize, and returns focus to its anchor.
 */
export function Popover({ anchor, onClose, label, children }) {
  const panel = useRef(null);
  const [position, setPosition] = useState(null);
  const onCloseRef = useRef(onClose);
  onCloseRef.current = onClose;

  useLayoutEffect(() => {
    const target = anchor.getBoundingClientRect();
    const box = panel.current.getBoundingClientRect();
    let top = target.bottom + GAP;
    let left = target.left;
    if (left + box.width > innerWidth - MARGIN) left = innerWidth - box.width - MARGIN;
    if (top + box.height > innerHeight - MARGIN) top = target.top - box.height - GAP;
    setPosition({ top: Math.max(MARGIN, top), left: Math.max(MARGIN, left) });
  }, [anchor]);

  // Focus once positioned: a hidden element cannot take focus.
  const placed = position !== null;
  useEffect(() => {
    if (placed) panel.current?.focus({ preventScroll: true });
  }, [placed]);

  useEffect(() => {
    const close = () => onCloseRef.current();
    const onPointer = (event) => {
      if (!panel.current?.contains(event.target) && !anchor.contains(event.target)) close();
    };
    const onKey = (event) => {
      if (event.key === "Escape") {
        close();
        anchor.focus?.();
      }
    };
    const onScroll = (event) => {
      if (!panel.current?.contains(event.target)) close();
    };
    document.addEventListener("pointerdown", onPointer);
    document.addEventListener("keydown", onKey);
    addEventListener("scroll", onScroll, true);
    addEventListener("resize", close);
    return () => {
      document.removeEventListener("pointerdown", onPointer);
      document.removeEventListener("keydown", onKey);
      removeEventListener("scroll", onScroll, true);
      removeEventListener("resize", close);
    };
  }, [anchor]);

  const style = position ? { top: `${position.top}px`, left: `${position.left}px` } : { visibility: "hidden" };
  return html`<div ref=${panel} class="popover" role="dialog" aria-label=${label} tabindex="-1" style=${style}>${children}</div>`;
}
