import { addDays, isWeekend } from "../lib/dates.js";

/**
 * Demo organisation. Everything here would come from the backend in a real
 * deployment; the shapes match what `api.js` returns.
 */

export const TEAMS = [
  { id: "phoenix", name: "Phoenix", project: "Customer Portal" },
  { id: "orion", name: "Orion", project: "Mobile Banking App" },
  { id: "atlas", name: "Atlas", project: "Internal Tools" },
  { id: "leadership", name: "Leadership", project: "Company" },
];

export const PEOPLE = [
  { id: "elena", name: "Elena Petrova", title: "CEO", teamId: "leadership", managerId: null },
  { id: "simona", name: "Simona Koleva", title: "HR specialist", teamId: "leadership", managerId: "elena" },
  { id: "ivan", name: "Ivan Georgiev", title: "Team lead", teamId: "phoenix", managerId: "elena" },
  { id: "georgi", name: "Georgi Todorov", title: "Frontend developer", teamId: "phoenix", managerId: "ivan" },
  { id: "petya", name: "Petya Stoyanova", title: "Backend developer", teamId: "phoenix", managerId: "ivan" },
  { id: "dimitar", name: "Dimitar Kolev", title: "QA engineer", teamId: "phoenix", managerId: "ivan" },
  { id: "yoana", name: "Yoana Petkova", title: "Product designer", teamId: "phoenix", managerId: "ivan" },
  { id: "boris", name: "Boris Iliev", title: "Full-stack developer", teamId: "phoenix", managerId: "ivan" },
  { id: "maria", name: "Maria Ivanova", title: "Team lead", teamId: "orion", managerId: "elena" },
  { id: "viktoria", name: "Viktoria Nikolova", title: "iOS developer", teamId: "orion", managerId: "maria" },
  { id: "aleksandar", name: "Aleksandar Popov", title: "Android developer", teamId: "orion", managerId: "maria" },
  { id: "desislava", name: "Десислава Йорданова", title: "Mobile QA", teamId: "orion", managerId: "maria" },
  { id: "nikolay", name: "Nikolay Dimitrov", title: "Team lead", teamId: "atlas", managerId: "elena" },
  { id: "stefan", name: "Stefan Marinov", title: "Backend developer", teamId: "atlas", managerId: "nikolay" },
  { id: "radostina", name: "Radostina Vasileva", title: "Data engineer", teamId: "atlas", managerId: "nikolay" },
  { id: "kaloyan", name: "Kaloyan Hristov", title: "DevOps engineer", teamId: "atlas", managerId: "nikolay" },
];

export const LEAVE_TYPES = [
  { id: "annual", label: "Annual leave", short: "Annual", icon: "plane", tracked: true },
  { id: "sick", label: "Sick leave", short: "Sick", icon: "thermometer", tracked: false },
  { id: "unpaid", label: "Personal / unpaid", short: "Unpaid", icon: "wallet", tracked: false },
  { id: "remote", label: "Remote / workation", short: "Workation", icon: "laptop", tracked: true },
];

/** How private leave (sick days) looks to people who may not see the reason. */
export const AWAY_TYPE = { id: "away", label: "Out of office", short: "Away", icon: "clock", tracked: false };

/** Who the view switcher signs in as. */
export const PERSONAS = { employee: "georgi", manager: "ivan" };

/** Yearly allowances in working days. Carried-over annual days count in the current year only. */
export const ALLOWANCES = { annual: 20, remote: 15 };
export const CARRY_OVER = { georgi: 3, ivan: 5, petya: 2, dimitar: 4, boris: 1, maria: 3, nikolay: 2 };

// [person, type, start (days from today), working days, status, note, decision note]
const SEED = [
  ["georgi", "annual", -150, 7, "approved", "Summer holiday at the seaside"],
  ["georgi", "annual", -88, 2, "approved", "Long weekend in Veliko Tarnovo"],
  ["georgi", "sick", -45, 2, "approved", "Flu"],
  ["georgi", "remote", -21, 5, "rejected", "Workation from Bansko", "It's release week, so we need everyone in the office. Could you move it to January?"],
  ["georgi", "remote", 9, 2, "cancelled", "Visiting family in Plovdiv"],
  ["georgi", "annual", 24, 3, "approved", "Christmas at home"],
  ["georgi", "annual", 52, 5, "pending", "Skiing in Pamporovo"],
  ["ivan", "annual", -60, 5, "approved", "Family trip"],
  ["ivan", "annual", 31, 4, "approved", "New Year with family"],
  ["ivan", "remote", 40, 3, "pending", "Working from the mountain house"],
  ["petya", "sick", -12, 1, "approved", ""],
  ["petya", "annual", 14, 3, "pending", "My sister's wedding"],
  ["dimitar", "remote", -35, 3, "rejected", "Workation in Greece", "Too close to the audit. Let's find another week."],
  ["dimitar", "annual", 24, 5, "pending", "Christmas with family abroad"],
  ["yoana", "annual", -2, 6, "approved", "Trip to Vienna"],
  ["yoana", "remote", 12, 4, "pending", "Workation from Lisbon"],
  ["boris", "sick", 0, 2, "approved", "Doctor's note sent to HR"],
  ["boris", "annual", 60, 10, "pending", "Two weeks in Japan"],
  ["maria", "annual", 17, 5, "approved", ""],
  ["viktoria", "unpaid", 5, 1, "pending", "Moving flat"],
  ["aleksandar", "annual", -1, 4, "approved", ""],
  ["desislava", "annual", 28, 5, "approved", ""],
  ["nikolay", "annual", -3, 7, "approved", ""],
  ["stefan", "remote", 3, 5, "approved", "Workation from Varna"],
  ["radostina", "unpaid", 11, 2, "approved", ""],
  ["kaloyan", "annual", 35, 5, "approved", ""],
  ["elena", "annual", 45, 5, "approved", ""],
  ["simona", "sick", -8, 3, "approved", ""],
  ["simona", "annual", 20, 3, "pending", ""],
];

function firstWeekday(iso) {
  let day = iso;
  while (isWeekend(day)) day = addDays(day, 1);
  return day;
}

/** ``workdays`` weekdays starting on or after today + ``offset``. */
function span(today, offset, workdays) {
  const start = firstWeekday(addDays(today, offset));
  let end = start;
  for (let counted = 1; counted < workdays; ) {
    end = addDays(end, 1);
    if (!isWeekend(end)) counted += 1;
  }
  return { start, end };
}

function stamp(iso, hours, minutes) {
  const [year, month, day] = iso.split("-").map(Number);
  return new Date(year, month - 1, day, hours, minutes).toISOString();
}

const earlier = (a, b) => (a < b ? a : b);

/** Seed requests dated around ``today``, so the demo always looks current. */
export function buildSeedRequests(today) {
  const people = new Map(PEOPLE.map((person) => [person.id, person]));
  return SEED.map(([personId, typeId, offset, workdays, status, note = "", decisionNote = ""], index) => {
    const { start, end } = span(today, offset, workdays);
    const createdOn = start <= today ? addDays(start, -(10 + (index % 9))) : addDays(today, -(1 + (index % 6)));
    const decided = status === "approved" || status === "rejected";
    return {
      id: `seed-${index + 1}`,
      personId,
      typeId,
      start,
      end,
      note,
      status,
      createdAt: stamp(createdOn, 9 + (index % 8), (index * 7) % 60),
      decidedBy: decided ? people.get(personId).managerId ?? personId : null,
      decidedAt: decided ? stamp(earlier(addDays(createdOn, 1), today), 8, (index * 11) % 60) : null,
      decisionNote,
      cancelledAt: status === "cancelled" ? stamp(earlier(addDays(createdOn, 1), today), 8, 5) : null,
    };
  });
}
