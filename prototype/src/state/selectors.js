import { ALLOWANCES, AWAY_TYPE, CARRY_OVER, PERSONAS } from "../data/mock.js";
import { addDays, eachDay, isWeekend, overlaps, todayISO } from "../lib/dates.js";
import { holidaysFor } from "../lib/holidays.js";

/** Pure functions that derive what the screens show from the store state. */

const THIS_YEAR = new Date().getFullYear();

/** Public and company holidays for last, this and next year. */
export const HOLIDAYS = holidaysFor([THIS_YEAR - 1, THIS_YEAR, THIS_YEAR + 1]);

/** Statuses that reserve days: they block overlaps and count against balances. */
export const ACTIVE = new Set(["pending", "approved"]);

export const currentUserId = (state) => PERSONAS[state.persona];
export const isManagerView = (state) => state.persona === "manager";

export const firstName = (person) => person.name.split(" ")[0];

/** "Georgi T." */
export function shortName(person) {
  const [first, last = ""] = person.name.split(" ");
  return last ? `${first} ${last[0]}.` : first;
}

export function workingDays(start, end) {
  if (!start || !end || end < start) return 0;
  let count = 0;
  for (const day of eachDay(start, end)) if (!isWeekend(day) && !HOLIDAYS.has(day)) count += 1;
  return count;
}

/** Working days plus what was left out, for the request summary. */
export function dayBreakdown(start, end) {
  if (!start || !end || end < start) return null;
  const days = eachDay(start, end);
  const weekends = days.filter(isWeekend).length;
  const holidays = days.filter((day) => !isWeekend(day) && HOLIDAYS.has(day)).map((day) => HOLIDAYS.get(day));
  return { calendarDays: days.length, working: days.length - weekends - holidays.length, weekends, holidays };
}

export function workingDaysInYear({ start, end }, year) {
  const from = start > `${year}-01-01` ? start : `${year}-01-01`;
  const to = end < `${year}-12-31` ? end : `${year}-12-31`;
  return from <= to ? workingDays(from, to) : 0;
}

export function allowanceFor(personId, typeId, year) {
  const base = ALLOWANCES[typeId];
  if (base == null) return null;
  return typeId === "annual" && year === THIS_YEAR ? base + (CARRY_OVER[personId] ?? 0) : base;
}

/**
 * Balance for one person, type and year:
 * taken (approved, already past), booked (approved, still ahead),
 * pending (waiting for a decision) and available (what is left to request).
 */
export function balanceFor(requests, personId, typeId, year, today = todayISO()) {
  const allowance = allowanceFor(personId, typeId, year);
  let taken = 0;
  let booked = 0;
  let pending = 0;
  for (const request of requests) {
    if (request.personId !== personId || request.typeId !== typeId || !ACTIVE.has(request.status)) continue;
    const days = workingDaysInYear(request, year);
    if (!days) continue;
    if (request.status === "pending") {
      pending += days;
    } else if (request.end < today) {
      taken += days;
    } else if (request.start >= today) {
      booked += days;
    } else {
      const past = workingDaysInYear({ start: request.start, end: addDays(today, -1) }, year);
      taken += past;
      booked += days - past;
    }
  }
  const available = allowance == null ? null : allowance - taken - booked - pending;
  return { year, allowance, taken, booked, pending, available };
}

/** Approved working days of one type in a year (for untracked types such as sick leave). */
export function approvedDays(requests, personId, typeId, year) {
  return requests
    .filter((r) => r.personId === personId && r.typeId === typeId && r.status === "approved")
    .reduce((sum, request) => sum + workingDaysInYear(request, year), 0);
}

export const reportsOf = (state, managerId) => state.people.filter((person) => person.managerId === managerId);

/** Requests from the people ``managerId`` approves. */
export function managedRequests(state, managerId) {
  const reports = new Set(reportsOf(state, managerId).map((person) => person.id));
  return state.requests.filter((request) => reports.has(request.personId));
}

/** Other active requests from the same team that overlap the given dates. */
export function conflictsFor(state, { id = null, personId, start, end }) {
  const teamId = state.peopleById.get(personId)?.teamId;
  return state.requests.filter(
    (other) =>
      other.id !== id &&
      other.personId !== personId &&
      ACTIVE.has(other.status) &&
      state.peopleById.get(other.personId)?.teamId === teamId &&
      overlaps(other.start, other.end, start, end),
  );
}

/** Notes and sick leave are visible to the requester and their manager only. */
export function canSeeDetails(state, request, viewerId) {
  if (request.personId === viewerId) return true;
  return state.peopleById.get(request.personId)?.managerId === viewerId;
}

/** The leave type to show: private sick leave appears as "Out of office". */
export function displayType(state, request, viewerId) {
  if (request.typeId === "sick" && !canSeeDetails(state, request, viewerId)) return AWAY_TYPE;
  return state.typesById.get(request.typeId);
}

export const byStart = (a, b) => a.start.localeCompare(b.start) || a.end.localeCompare(b.end);
export const byNewest = (a, b) => b.createdAt.localeCompare(a.createdAt);

export function countByStatus(requests) {
  const counts = { all: requests.length, pending: 0, approved: 0, rejected: 0, cancelled: 0 };
  for (const request of requests) counts[request.status] += 1;
  return counts;
}
