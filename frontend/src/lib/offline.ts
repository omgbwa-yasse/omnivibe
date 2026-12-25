/**
 * Shared offline mode (add-on offline), browser side. Each field app (pos, fleet, microfinance) keeps on the
 * device: its last snapshot of the server data, and an outbox of operations done without network. Each
 * operation carries an id drawn here; the server applies an id once, so sending twice is harmless.
 */
export type OfflineOp = { id: string; kind: string; at: string; data: Record<string, unknown>; label: string };
export type OfflineResult = { id: string; status: "applied" | "refused"; result: Record<string, unknown>; error: string; duplicate?: boolean };
export type Refused = { id: string; label: string; error: string; at: string };

export const OFFLINE_EVENT = "omni-offline";
const k = (app: string, entity: number, what: string) => `omni.offline.${app}.${entity}.${what}`;

function read<T>(key: string, fallback: T): T {
  if (typeof window === "undefined") return fallback;
  try {
    const raw = window.localStorage.getItem(key);
    return raw ? (JSON.parse(raw) as T) : fallback;
  } catch {
    return fallback;
  }
}

function write(key: string, value: unknown) {
  window.localStorage.setItem(key, JSON.stringify(value));
  window.dispatchEvent(new Event(OFFLINE_EVENT));
}

export function newId(app: string): string {
  const rnd = typeof crypto !== "undefined" && "randomUUID" in crypto ? crypto.randomUUID() : `${Date.now()}-${Math.random()}`;
  return `${app}-${rnd}`;
}

/** Short name of this device, kept once: used in local ticket and receipt numbers. */
export function deviceCode(): string {
  let code = read<string>("omni.offline.device", "");
  if (!code) {
    code = Math.random().toString(36).slice(2, 6).toUpperCase();
    window.localStorage.setItem("omni.offline.device", JSON.stringify(code));
  }
  return code;
}

/** Next local number for this app on this device: PREFIX-DEVICE-0001. */
export function nextLocalNumber(app: string, entity: number, prefix: string): string {
  const n = read<number>(k(app, entity, "seq"), 0) + 1;
  window.localStorage.setItem(k(app, entity, "seq"), JSON.stringify(n));
  return `${prefix}-${deviceCode()}-${String(n).padStart(4, "0")}`;
}

export const readSnapshot = <T>(app: string, entity: number): T | null => read<T | null>(k(app, entity, "snapshot"), null);
export const saveSnapshot = (app: string, entity: number, snap: unknown) => write(k(app, entity, "snapshot"), snap);

export const readOutbox = (app: string, entity: number): OfflineOp[] => read<OfflineOp[]>(k(app, entity, "outbox"), []);
export function enqueue(app: string, entity: number, kind: string, data: Record<string, unknown>, label: string): OfflineOp {
  const op = { id: newId(app), kind, at: new Date().toISOString(), data, label };
  write(k(app, entity, "outbox"), [...readOutbox(app, entity), op]);
  return op;
}
export const dropOps = (app: string, entity: number, ids: string[]) =>
  write(k(app, entity, "outbox"), readOutbox(app, entity).filter((o) => !ids.includes(o.id)));

export const readRefused = (app: string, entity: number): Refused[] => read<Refused[]>(k(app, entity, "refused"), []);
export const addRefused = (app: string, entity: number, rows: Refused[]) =>
  write(k(app, entity, "refused"), [...rows, ...readRefused(app, entity)].slice(0, 50));
export const clearRefused = (app: string, entity: number) => write(k(app, entity, "refused"), []);

/** Results of applied operations kept a while (e.g. the server ticket number of a local ticket). */
export const readApplied = (app: string, entity: number): Record<string, Record<string, unknown>> =>
  read(k(app, entity, "applied"), {});
export function addApplied(app: string, entity: number, rows: OfflineResult[]) {
  const all = { ...readApplied(app, entity) };
  for (const r of rows) all[r.id] = r.result;
  const keys = Object.keys(all);
  for (const key of keys.slice(0, Math.max(0, keys.length - 200))) delete all[key];
  write(k(app, entity, "applied"), all);
}

export const subscribeOffline = (cb: () => void) => {
  window.addEventListener("online", cb);
  window.addEventListener("offline", cb);
  window.addEventListener(OFFLINE_EVENT, cb);
  window.addEventListener("storage", cb);
  return () => {
    window.removeEventListener("online", cb);
    window.removeEventListener("offline", cb);
    window.removeEventListener(OFFLINE_EVENT, cb);
    window.removeEventListener("storage", cb);
  };
};
