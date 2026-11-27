/**
 * Date helpers. Dates travel through the app as local ISO strings
 * ("2026-12-07"), so they compare with plain string comparison.
 */

const DAY_MS = 86_400_000;

export function parseISO(iso) {
  const [year, month, day] = iso.split("-").map(Number);
  return new Date(year, month - 1, day);
}

export function toISO(date) {
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");
  return `${date.getFullYear()}-${month}-${day}`;
}

export const todayISO = () => toISO(new Date());

export function addDays(iso, amount) {
  const date = parseISO(iso);
  date.setDate(date.getDate() + amount);
  return toISO(date);
}

/** Whole days from ``from`` to ``to`` (negative when ``to`` is earlier). */
export const daysBetween = (from, to) => Math.round((parseISO(to) - parseISO(from)) / DAY_MS);

export function eachDay(start, end) {
  const days = [];
  for (let day = start; day <= end; day = addDays(day, 1)) days.push(day);
  return days;
}

/** Monday = 0 … Sunday = 6. */
export const weekdayIndex = (iso) => (parseISO(iso).getDay() + 6) % 7;
export const isWeekend = (iso) => weekdayIndex(iso) >= 5;
export const yearOf = (iso) => Number(iso.slice(0, 4));
export const overlaps = (aStart, aEnd, bStart, bEnd) => aStart <= bEnd && bStart <= aEnd;

export const startOfMonth = (iso) => `${iso.slice(0, 7)}-01`;

export function addMonths(iso, amount) {
  const date = parseISO(startOfMonth(iso));
  date.setMonth(date.getMonth() + amount);
  return toISO(date);
}

export function endOfMonth(iso) {
  const first = parseISO(startOfMonth(iso));
  return toISO(new Date(first.getFullYear(), first.getMonth() + 1, 0));
}

/** The Monday-to-Sunday weeks that cover the month of ``iso``. */
export function monthWeeks(iso) {
  const first = startOfMonth(iso);
  const last = endOfMonth(iso);
  const days = eachDay(addDays(first, -weekdayIndex(first)), addDays(last, 6 - weekdayIndex(last)));
  const weeks = [];
  for (let index = 0; index < days.length; index += 7) weeks.push(days.slice(index, index + 7));
  return weeks;
}

/** The first day on or after ``iso`` that is neither a weekend nor a holiday. */
export function nextWorkday(iso, holidays = new Map()) {
  let day = iso;
  while (isWeekend(day) || holidays.has(day)) day = addDays(day, 1);
  return day;
}

// --- Formatting (British English: "7 Dec 2026") ---------------------------------

const formatters = {
  day: new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short", year: "numeric" }),
  dayMonth: new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short" }),
  monthYear: new Intl.DateTimeFormat("en-GB", { month: "short", year: "numeric" }),
  monthLong: new Intl.DateTimeFormat("en-GB", { month: "long", year: "numeric" }),
  weekday: new Intl.DateTimeFormat("en-GB", { weekday: "short", day: "numeric", month: "short" }),
  weekdayShort: new Intl.DateTimeFormat("en-GB", { weekday: "short" }),
  long: new Intl.DateTimeFormat("en-GB", { weekday: "long", day: "numeric", month: "long", year: "numeric" }),
};

export const formatDay = (iso) => formatters.day.format(parseISO(iso));
export const formatDayMonth = (iso) => formatters.dayMonth.format(parseISO(iso));
export const formatWeekday = (iso) => formatters.weekday.format(parseISO(iso));
export const formatWeekdayShort = (iso) => formatters.weekdayShort.format(parseISO(iso));
export const formatMonth = (iso) => formatters.monthLong.format(parseISO(iso));
export const formatLong = (iso) => formatters.long.format(parseISO(iso));

/** "7–11 Dec 2026", "30 Nov – 4 Dec 2026", "28 Dec 2026 – 4 Jan 2027". */
export function formatRange(start, end) {
  if (!start) return "";
  if (!end || start === end) return formatDay(start);
  const a = parseISO(start);
  const b = parseISO(end);
  if (a.getFullYear() !== b.getFullYear()) return `${formatDay(start)} – ${formatDay(end)}`;
  if (a.getMonth() !== b.getMonth()) return `${formatDayMonth(start)} – ${formatDay(end)}`;
  return `${a.getDate()}–${b.getDate()} ${formatters.monthYear.format(b)}`;
}

/** "today", "tomorrow", "in 5 days", "3 days ago". */
export function relativeDay(iso, today = todayISO()) {
  const diff = daysBetween(today, iso);
  if (diff === 0) return "today";
  if (diff === 1) return "tomorrow";
  if (diff === -1) return "yesterday";
  return diff > 0 ? `in ${diff} days` : `${-diff} days ago`;
}

/** "just now", "12 min ago", "3 h ago", "4 days ago". */
export function relativeTime(timestamp, now = new Date()) {
  const minutes = Math.round((now - new Date(timestamp)) / 60_000);
  if (minutes < 1) return "just now";
  if (minutes < 60) return `${minutes} min ago`;
  const hours = Math.round(minutes / 60);
  if (hours < 24) return `${hours} h ago`;
  const days = Math.round(hours / 24);
  if (days < 30) return `${days} ${days === 1 ? "day" : "days"} ago`;
  return formatDay(toISO(new Date(timestamp)));
}
