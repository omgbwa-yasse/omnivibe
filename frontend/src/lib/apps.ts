import "server-only";

import { request } from "./api";

/**
 * Data layer of the generic business screens (/apps): every module built on omni/sector.py
 * describes itself at GET /<module>/_schema (objects, fields, choices, links, actions, rights),
 * and exposes GET/POST /<module>/<objects>, GET/PATCH/DELETE …/<id>, POST …/<id>/<action>.
 */
export type FieldType =
  | "text"
  | "textarea"
  | "email"
  | "url"
  | "integer"
  | "decimal"
  | "boolean"
  | "date"
  | "datetime"
  | "time"
  | "json"
  | "choice"
  | "relation";

export type FieldMeta = {
  name: string; // attname: customer_id
  field: string; // customer
  label: string;
  type: FieldType;
  required: boolean;
  writable: boolean;
  help: string;
  choices?: { value: string; label: string }[];
  /** `extra`: filters of the picker (e.g. the members of one association only). */
  related?: { endpoint: string; label_field: string; module?: string; extra?: Record<string, string> } | null;
  /** JSON list of short words, entered as tags. */
  list?: boolean;
  default?: unknown;
  searchable?: boolean;
  sortable?: boolean;
};

export type ActionMeta = {
  name: string;
  params: { name: string; type: FieldType; required: boolean; default: unknown }[];
  free: boolean;
  sources?: string[];
  target?: string;
};

export type ResourceMeta = {
  model: string;
  endpoint: string;
  slug: string;
  label: string;
  label_plural: string;
  /** Optional sub-domain heading of the module page (empty: one flat list). */
  group?: string;
  /** ORM filter path used by the Associations scope switcher, when applicable. */
  association_filter?: string | null;
  /** Optional Lucide icon and short menu label chosen by the module (else guessed on screen). */
  icon?: string;
  short?: string;
  /** Side menu (docs/menu-lateral.md): rank among the pinned entries, and the one « New … » button. */
  pin?: number | null;
  create?: boolean | null;
  /** Side menu counter: query string of the work queue counted on the pinned entry (e.g. "status=submitted"). */
  count?: string | null;
  fields: FieldMeta[];
  children: { endpoint: string; fk: string; label: string }[];
  /** Endpoint of the parent record when this is a sub-record (shown inside its parent, not in the menu). */
  part_of?: string | null;
  /** Date field of the calendar view chosen by the module (else guessed). */
  calendar?: string | null;
  actions: ActionMeta[];
  has_state: boolean;
  /** false: records are archived (action « archive »), never deleted. */
  deletable?: boolean;
};

export type ModuleSchema = {
  module: string;
  number: number | null;
  label: string;
  resources: ResourceMeta[];
  rights: { view: boolean; manage: boolean; operate: boolean };
};

export type Row = Record<string, unknown> & { id: number | string; _label?: string };
export type Page = { data: Row[]; total: number; limit: number; offset: number };

export const schema = (module: string) => request<ModuleSchema>("GET", `/${module}/_schema`);

/** Dashboard of a module (GET /<module>/_dashboard): business indicators and records per state. */
export type Kpi = {
  key: string;
  label: string;
  kind: "number" | "money" | "percent";
  hint: string;
  tone: "" | "warn" | "good";
  value: string;
  link?: string;
};
export type StateBreakdown = {
  endpoint: string;
  slug: string;
  label: string;
  counts: { value: string; label: string; count: number }[];
};
export type ModuleDashboard = { module: string; entity: number; kpis: Kpi[]; states: StateBreakdown[] };

export const dashboard = (module: string, entity: number) =>
  request<ModuleDashboard>("GET", `/${module}/_dashboard?entity=${entity}`);

export function resourceOf(s: ModuleSchema, slug: string): ResourceMeta | undefined {
  return s.resources.find((r) => r.slug === slug);
}

export function list(endpoint: string, params: Record<string, string | number | undefined>): Promise<Page> {
  const qs = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) if (v !== undefined && v !== "") qs.set(k, String(v));
  return request<Page>("GET", `/${endpoint}?${qs.toString()}`);
}

export const detail = (endpoint: string, id: string) => request<Row>("GET", `/${endpoint}/${encodeURIComponent(id)}`);

/** Options of the link fields of a resource: {field name: [{value, label}]} (200 first records). */
export async function relationOptions(
  fields: FieldMeta[],
  entityId: number,
): Promise<Record<string, { value: string; label: string }[]>> {
  const out: Record<string, { value: string; label: string }[]> = {};
  const wanted = fields.filter((f) => f.type === "relation" && f.related && f.writable);
  await Promise.all(
    wanted.map(async (f) => {
      try {
        const page = await list(f.related!.endpoint, { entity: entityId, limit: 200, ...f.related!.extra });
        out[f.name] = page.data.map((r) => ({
          value: String(r.id),
          label: String(r[f.related!.label_field] ?? r._label ?? r.id),
        }));
      } catch {
        // module of the linked object not readable: no entry, the id can still be typed
      }
    }),
  );
  return out;
}

/** Field used for the search box: the first text field among the usual label fields. */
export function searchField(r: ResourceMeta): string | undefined {
  const names = ["number", "name", "title", "code", "label", "event_name", "deceased_name", "vin", "tag"];
  return names.find((n) => r.fields.some((f) => f.name === n && ["text", "textarea"].includes(f.type)));
}

/** Columns of a list: the label, the state, then up to five informative fields. */
export function listColumns(r: ResourceMeta): FieldMeta[] {
  const skip = new Set(["id", "created_at", "updated_at", searchField(r)]);
  const state = r.fields.filter((f) => f.field === "state" || f.field === "status");
  const rest = r.fields.filter(
    (f) => !skip.has(f.name) && !state.includes(f) && !["textarea", "json"].includes(f.type),
  );
  return [...state, ...rest.slice(0, 5)];
}

export type HistoryEntry = {
  id: number;
  at: string;
  action: string;
  actor: string | null;
  data: { changes?: Record<string, [unknown, unknown]>; text?: string; from?: string; to?: string; reason?: string };
};

export const history = (endpoint: string, id: string) =>
  request<{ data: HistoryEntry[] }>("GET", `/${endpoint}/${encodeURIComponent(id)}/history`).then((r) => r.data);
