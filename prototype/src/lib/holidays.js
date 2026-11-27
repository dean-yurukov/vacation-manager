import { addDays, isWeekend } from "./dates.js";

/** Bulgarian public holidays with a fixed date. */
const FIXED = [
  ["01-01", "New Year's Day"],
  ["03-03", "Liberation Day"],
  ["05-01", "Labour Day"],
  ["05-06", "St George's Day"],
  ["05-24", "Culture and Literacy Day"],
  ["09-06", "Unification Day"],
  ["09-22", "Independence Day"],
  ["12-24", "Christmas Eve"],
  ["12-25", "Christmas Day"],
  ["12-26", "Second day of Christmas"],
];

/** Days the company closes on top of public holidays. */
const COMPANY_DAYS = [["12-31", "Company day off"]];

/** Orthodox Easter Sunday: Meeus' Julian algorithm, moved to the Gregorian calendar (1900–2099). */
export function orthodoxEaster(year) {
  const a = year % 4;
  const b = year % 7;
  const c = year % 19;
  const d = (19 * c + 15) % 30;
  const e = (2 * a + 4 * b - d + 34) % 7;
  const month = Math.floor((d + e + 114) / 31);
  const day = ((d + e + 114) % 31) + 1;
  const julian = `${year}-${String(month).padStart(2, "0")}-${String(day).padStart(2, "0")}`;
  return addDays(julian, 13);
}

/** Map of ISO date → { date, name, kind } for one year. */
export function holidaysForYear(year) {
  const days = new Map();
  const add = (iso, name, kind) => {
    if (!days.has(iso)) days.set(iso, { date: iso, name, kind });
  };

  for (const [monthDay, name] of FIXED) add(`${year}-${monthDay}`, name, "public");

  const easter = orthodoxEaster(year);
  add(addDays(easter, -2), "Good Friday", "public");
  add(addDays(easter, -1), "Holy Saturday", "public");
  add(easter, "Easter Sunday", "public");
  add(addDays(easter, 1), "Easter Monday", "public");

  // A fixed holiday that falls on a weekend gives the next free working day off.
  for (const [monthDay, name] of FIXED) {
    const iso = `${year}-${monthDay}`;
    if (!isWeekend(iso)) continue;
    let substitute = addDays(iso, 1);
    while (isWeekend(substitute) || days.has(substitute)) substitute = addDays(substitute, 1);
    add(substitute, `${name} (day off)`, "public");
  }

  for (const [monthDay, name] of COMPANY_DAYS) add(`${year}-${monthDay}`, name, "company");
  return days;
}

const cache = new Map();

/** Holidays of several years merged into one map. */
export function holidaysFor(years) {
  const merged = new Map();
  for (const year of years) {
    if (!cache.has(year)) cache.set(year, holidaysForYear(year));
    for (const [iso, holiday] of cache.get(year)) merged.set(iso, holiday);
  }
  return merged;
}
