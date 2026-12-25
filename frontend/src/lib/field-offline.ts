/**
 * Offline mode of the technician (module 77): actions done without network are kept on the phone
 * (localStorage) with their real time, then sent in order when the network is back. Django checks
 * them like any other call (rights, states, time ≤ 72 h, never before the previous step).
 */
export type OutboxEntry = {
  key: string;
  id: string; // intervention
  number: string;
  action: "start-travel" | "arrive" | "complete";
  body: Record<string, unknown>;
  at: string; // ISO time on the phone
};

const KEY = "omni.field.outbox";
export const OUTBOX_EVENT = "omni-field-outbox";

export function readOutbox(): OutboxEntry[] {
  if (typeof window === "undefined") return [];
  try {
    return JSON.parse(window.localStorage.getItem(KEY) ?? "[]") as OutboxEntry[];
  } catch {
    return [];
  }
}

function write(list: OutboxEntry[]) {
  window.localStorage.setItem(KEY, JSON.stringify(list));
  window.dispatchEvent(new Event(OUTBOX_EVENT));
}

export function enqueue(entry: Omit<OutboxEntry, "key" | "at">): void {
  const at = new Date().toISOString();
  write([
    ...readOutbox(),
    { ...entry, at, key: `${entry.id}:${entry.action}:${at}`, body: { ...entry.body, occurred_at: at } },
  ]);
}

export function dropEntry(key: string): void {
  write(readOutbox().filter((e) => e.key !== key));
}

export const isOffline = () => typeof navigator !== "undefined" && navigator.onLine === false;

/** Report, checklist answers and parts of the completion form, as the API expects them. */
export function completionBody(form: FormData): Record<string, unknown> {
  const str = (k: string) => String(form.get(k) ?? "").trim();
  const checklist: Record<string, string | boolean> = {};
  for (const [k, v] of form.entries()) {
    if (k.startsWith("check_")) checklist[k.slice(6)] = v === "on" ? true : String(v);
  }
  const labels = form.getAll("part_label").map(String);
  const qty = form.getAll("part_quantity").map(String);
  const cost = form.getAll("part_cost").map(String);
  const product = form.getAll("part_product").map(String);
  const parts = labels
    .map((label, n) => ({
      label: label.trim(),
      quantity: qty[n] ?? "",
      unit_cost: cost[n] || null,
      product_id: product[n] || null,
    }))
    .filter((p) => p.label || p.product_id); // a product alone takes its name
  return {
    report: str("report"),
    checklist,
    parts,
    signature: str("signature"),
    signed_by: str("signed_by"),
    customer_absent_reason: str("customer_absent_reason"),
  };
}
