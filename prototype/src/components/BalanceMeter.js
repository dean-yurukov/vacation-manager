import { html } from "../lib/html.js";

/**
 * A stacked bar of one allowance: used, upcoming, pending and (optionally)
 * the request being drafted. The empty track is what is still available.
 */
export function BalanceMeter({ balance, extra = 0, label, size = "md" }) {
  const used = balance.taken + balance.booked + balance.pending;
  const total = Math.max(balance.allowance, used + extra, 1);
  const segments = [
    ["taken", balance.taken],
    ["booked", balance.booked],
    ["pending", balance.pending],
    [balance.available - extra < 0 ? "over" : "request", extra],
  ].filter(([, days]) => days > 0);

  return html`<div class=${`meter meter-${size}`} role="img" aria-label=${label}>
    ${segments.map(
      ([kind, days]) => html`<span key=${kind} class=${`meter-seg is-${kind}`} style=${{ width: `${(days / total) * 100}%` }}></span>`,
    )}
  </div>`;
}
