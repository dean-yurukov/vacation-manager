import { LEAVE_TYPES, PEOPLE, TEAMS, buildSeedRequests } from "./mock.js";
import { todayISO } from "../lib/dates.js";

/**
 * A pretend backend. Every method is async and returns plain JSON, just like
 * a REST client. To connect a real server (for example the Django app in this
 * repository), replace these bodies with fetch() calls: the rest of the app
 * only ever talks to `api`.
 */

const STORAGE_KEY = "vm-proto:db:v1";
const LATENCY_MS = 320;
const NOTE_LIMIT = 300;
const ACTIVE = new Set(["pending", "approved"]);

export class ApiError extends Error {}

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
const copy = (value) => structuredClone(value);

const seedDb = () => ({ requests: buildSeedRequests(todayISO()), sequence: 1 });

function loadDb() {
  try {
    const saved = JSON.parse(localStorage.getItem(STORAGE_KEY));
    if (Array.isArray(saved?.requests)) return saved;
  } catch {
    // Unreadable or blocked storage: start from the seed data.
  }
  return seedDb();
}

let db = loadDb();
persist();

function persist() {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(db));
  } catch {
    // Private windows may block storage; the demo then lives in memory only.
  }
}

function findRequest(id) {
  const request = db.requests.find((item) => item.id === id);
  if (!request) throw new ApiError("This request no longer exists.");
  return request;
}

export const api = {
  async bootstrap() {
    await sleep(150);
    return copy({ people: PEOPLE, teams: TEAMS, leaveTypes: LEAVE_TYPES, requests: db.requests });
  },

  async createRequest({ personId, typeId, start, end, note = "" }) {
    await sleep(LATENCY_MS);
    if (!PEOPLE.some((person) => person.id === personId)) throw new ApiError("Unknown employee.");
    if (!LEAVE_TYPES.some((type) => type.id === typeId)) throw new ApiError("Unknown type of leave.");
    if (!start || !end || end < start) throw new ApiError("The dates are not valid.");
    const clash = db.requests.find(
      (other) => other.personId === personId && ACTIVE.has(other.status) && other.start <= end && other.end >= start,
    );
    if (clash) throw new ApiError("These dates overlap another request of yours.");

    const request = {
      id: `req-${Date.now().toString(36)}-${db.sequence++}`,
      personId,
      typeId,
      start,
      end,
      note: note.slice(0, NOTE_LIMIT),
      status: "pending",
      createdAt: new Date().toISOString(),
      decidedBy: null,
      decidedAt: null,
      decisionNote: "",
      cancelledAt: null,
    };
    db.requests.push(request);
    persist();
    return copy(request);
  },

  async cancelRequest(id, personId) {
    await sleep(LATENCY_MS);
    const request = findRequest(id);
    if (request.personId !== personId) throw new ApiError("You can only cancel your own requests.");
    if (request.status !== "pending") throw new ApiError("Only pending requests can be cancelled.");
    Object.assign(request, { status: "cancelled", cancelledAt: new Date().toISOString() });
    persist();
    return copy(request);
  },

  async decideRequest(id, { decision, note = "", deciderId }) {
    await sleep(LATENCY_MS);
    if (decision !== "approved" && decision !== "rejected") throw new ApiError("Unknown decision.");
    const request = findRequest(id);
    if (request.status !== "pending") throw new ApiError("Someone already decided on this request.");
    const person = PEOPLE.find((item) => item.id === request.personId);
    if (person?.managerId !== deciderId) throw new ApiError("Only the employee's manager can decide on this request.");
    Object.assign(request, {
      status: decision,
      decidedBy: deciderId,
      decidedAt: new Date().toISOString(),
      decisionNote: note.slice(0, NOTE_LIMIT),
    });
    persist();
    return copy(request);
  },

  /** Put a request back exactly as it was (powers "Undo"). */
  async restoreRequest(snapshot) {
    await sleep(LATENCY_MS / 2);
    const index = db.requests.findIndex((item) => item.id === snapshot.id);
    if (index === -1) db.requests.push(copy(snapshot));
    else db.requests[index] = copy(snapshot);
    persist();
    return copy(snapshot);
  },

  async reset() {
    await sleep(LATENCY_MS);
    db = seedDb();
    persist();
    return copy(db.requests);
  },
};
