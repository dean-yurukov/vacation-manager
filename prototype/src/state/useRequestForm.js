import { useMemo, useState } from "preact/hooks";
import { addDays, formatRange, nextWorkday, todayISO, yearOf } from "../lib/dates.js";
import { ACTIVE, HOLIDAYS, balanceFor, conflictsFor, dayBreakdown, workingDaysInYear } from "./selectors.js";

/** Form state and live validation shared by the request drawer and the quick request. */

export const NOTE_LIMIT = 300;
export const SICK_BACKDATE_DAYS = 30;

function defaults(today) {
  const day = nextWorkday(today, HOLIDAYS);
  return { typeId: "annual", start: day, end: day, note: "" };
}

function yearsBetween(start, end) {
  const years = [];
  for (let year = yearOf(start); year <= yearOf(end); year += 1) years.push(year);
  return years;
}

export function analyse(state, userId, values, today) {
  const { typeId, start, end, note } = values;
  const type = state.typesById.get(typeId);
  const earliest = typeId === "sick" ? addDays(today, -SICK_BACKDATE_DAYS) : today;
  const errors = {};

  if (!start) errors.start = "Choose a start date.";
  else if (start < earliest) {
    errors.start =
      typeId === "sick" ? `Sick leave can start at most ${SICK_BACKDATE_DAYS} days ago.` : "Choose today or a later date.";
  }
  if (!end) errors.end = "Choose an end date.";
  else if (start && end < start) errors.end = "The end date can't be before the start date.";
  if (note.length > NOTE_LIMIT) errors.note = `Keep the note under ${NOTE_LIMIT} characters.`;

  const breakdown = !errors.start && !errors.end ? dayBreakdown(start, end) : null;
  const days = breakdown?.working ?? 0;
  if (breakdown && days === 0) errors.dates = "These dates are all weekends or public holidays, so there is nothing to request.";

  const clash = breakdown
    ? state.requests.find(
        (other) => other.personId === userId && ACTIVE.has(other.status) && other.start <= end && other.end >= start,
      )
    : null;
  if (clash) {
    const clashType = state.typesById.get(clash.typeId).label.toLowerCase();
    errors.dates = `You already have ${clashType} on ${formatRange(clash.start, clash.end)} (${clash.status}).`;
  }

  const balances =
    breakdown && type?.tracked
      ? yearsBetween(start, end)
          .map((year) => {
            const balance = balanceFor(state.requests, userId, typeId, year, today);
            const needed = workingDaysInYear({ start, end }, year);
            return { ...balance, needed, after: balance.available - needed };
          })
          .filter((balance) => balance.needed > 0)
      : [];

  const short = balances.find((balance) => balance.after < 0);
  if (short) {
    errors.balance = `This needs ${short.needed} ${short.needed === 1 ? "day" : "days"} of ${type.label.toLowerCase()} in ${short.year}, but you have ${short.available} left. Shorten the dates or choose Personal / unpaid.`;
  }

  const coverage = breakdown ? conflictsFor(state, { personId: userId, start, end }) : [];
  const canSubmit = Object.keys(errors).length === 0 && days > 0;
  return { type, errors, breakdown, days, balances, coverage, canSubmit, earliest };
}

export function useRequestForm(state, userId, prefill) {
  const today = todayISO();
  const [values, setValues] = useState(() => ({ ...defaults(today), ...(prefill ?? {}) }));

  function setField(name, value) {
    setValues((current) => {
      const next = { ...current, [name]: value };
      if (name === "start" && value && (!next.end || next.end < value)) next.end = value;
      return next;
    });
  }

  const reset = (nextPrefill) => setValues({ ...defaults(today), ...(nextPrefill ?? {}) });
  const analysis = useMemo(
    () => analyse(state, userId, values, today),
    [state.requests, state.typesById, userId, values, today],
  );
  return { values, setField, reset, ...analysis };
}
