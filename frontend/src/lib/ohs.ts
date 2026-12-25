import "server-only";

import type { Tone } from "./labels";
import { request } from "./api";

/** Module 128 Santé et sécurité au travail: types and reads (modules/ohs/api). */

type Params = Record<string, string | number | undefined>;
const qs = (p: Params) => {
  const q = new URLSearchParams();
  for (const [k, v] of Object.entries(p)) if (v !== undefined && v !== "") q.set(k, String(v));
  return q.toString();
};
const get = <T>(path: string, p: Params = {}) => request<T>("GET", `/ohs/${path}?${qs(p)}`);

export const INCIDENT_TONE: Record<string, Tone> = {
  reported: "info",
  investigating: "warning",
  actions: "brand",
  closed: "success",
  dismissed: "neutral",
};
export const KIND_TONE: Record<string, Tone> = {
  near_miss: "info",
  dangerous: "info",
  first_aid: "warning",
  damage: "warning",
  lost_time: "danger",
  commuting: "danger",
  disease: "danger",
  fatal: "danger",
};
export const PERMIT_TONE: Record<string, Tone> = {
  requested: "info",
  approved: "success",
  closed: "neutral",
  expired: "warning",
  rejected: "danger",
  cancelled: "neutral",
};
export const ACTION_TONE: Record<string, Tone> = { open: "brand", done: "success", cancelled: "neutral" };
export const KINDS = [
  "near_miss",
  "dangerous",
  "first_aid",
  "lost_time",
  "commuting",
  "disease",
  "fatal",
  "damage",
] as const;

export type Rights = {
  view: boolean;
  declare: boolean;
  manage: boolean;
  medical: boolean;
  approve: boolean;
  report: boolean;
  reference: boolean;
  admin: boolean;
};
export type Attachment = {
  id: string;
  title: string;
  size: number;
  medical: boolean;
  content_type?: string;
  uploaded_by?: string;
  created_at?: string;
};
export type Zone = { id: string; code: string; name: string; is_active: boolean };
export type Site = {
  id: string;
  code: string;
  name: string;
  address: string;
  is_active: boolean;
  manager_id: number | null;
  zones: Zone[];
};
export type RefRow = {
  id: string;
  code: string;
  name: string;
  is_active: boolean;
  is_system: boolean;
  category?: string;
  standard?: string;
  sizes?: string[];
  renewal_months?: number;
  items?: { code: string; label: string }[];
  qualifications?: string[];
  checklist?: string[];
  max_hours?: number;
};
export type IncidentRow = {
  id: string;
  number: string;
  kind: string;
  status: string;
  title: string;
  site: string;
  zone: string;
  occurred_at: string;
  declarable: boolean;
  declaration_due: string | null;
  declared_on: string | null;
  declaration_late: boolean;
};
export type ActionRow = {
  id: string;
  kind: string;
  title: string;
  status: string;
  due_on: string;
  done_on: string | null;
  owner: string;
  task_id: string | null;
  origin: string;
  origin_label: string;
  overdue: boolean;
};
export type Victim = {
  id: string;
  name: string;
  employee_id: string | null;
  injury?: string;
  body_part?: string;
  lost_days?: number;
  sick_leave_from?: string | null;
  sick_leave_to?: string | null;
  medical_note?: string;
};
export type Cause = { id: string; label: string; parent: string | null };
export type IncidentDetail = IncidentRow & {
  description: string;
  immediate_measures: string;
  reported_by: string;
  reported_at: string;
  investigator: string;
  causes: Cause[];
  findings: string;
  declaration_ref: string;
  dismiss_reason: string;
  closed_at: string | null;
  medical: boolean;
  victims: Victim[];
  witnesses: { id: string; name: string; contact: string; statement: string }[];
  actions: ActionRow[];
  attachments: Attachment[];
  can_attach: boolean;
  allowed_actions: string[];
};
export type PpeRow = {
  id: string;
  employee: string;
  employee_id: string;
  item: string;
  item_id: string;
  size: string;
  quantity: number;
  issued_on: string;
  renew_on: string | null;
  acknowledged: boolean;
  status: string;
  returned_on: string | null;
  note: string;
  renew_due: boolean;
};
export type HazardRow = {
  id: string;
  site: string;
  site_id: string;
  zone: string;
  category: string;
  activity: string;
  description: string;
  exposed: number;
  severity: number;
  probability: number;
  score: number;
  existing_measures: string;
  residual_score: number | null;
  high: boolean;
  needs_action: boolean;
  open_actions: number;
  assessed_on: string;
  review_due: string;
  review_overdue: boolean;
  attachments: Attachment[];
};
export type InspectionRow = {
  id: string;
  number: string;
  site: string;
  zone: string;
  template: string;
  items: { code: string; label: string }[];
  planned_on: string;
  inspector: string;
  status: string;
  done_on: string | null;
  answers: Record<string, string>;
  score: number | null;
  notes: string;
  failed: { code: string; label: string }[];
  late: boolean;
  actions: ActionRow[];
  attachments: Attachment[];
};
export type PermitRow = {
  id: string;
  number: string;
  type: string;
  checklist: string[];
  qualifications: string[];
  site: string;
  zone: string;
  work: string;
  contractor: string;
  workers: string[];
  valid_from: string;
  valid_to: string;
  status: string;
  precautions: string[];
  requested_by: string;
  approved_by: string;
  note: string;
  missing: { employee: string; qualification: string }[];
  allowed_actions: string[];
};
export type Kpis = {
  year: number;
  headcount: number;
  hours: string;
  tf: string | null;
  tg: string | null;
  lost_time: number;
  lost_days: number;
  near_misses: number;
  days_without_accident: number | null;
  open_incidents: number;
  declarations_pending: number;
  declarations_late: number;
  actions_open: number;
  actions_overdue: number;
  hazards: number;
  hazards_high: number;
  reviews_overdue: number;
  ppe_due: number;
  permits_active: number;
  inspections_late: number;
  by_kind: Record<string, number>;
  monthly: { month: number; incidents: number; lost_time: number; near_miss: number }[];
};
export type Me = {
  rights: Rights;
  employee: { id: string; name: string } | null;
  ppe: PpeRow[];
  incidents: IncidentRow[];
  sites: Site[];
};
export type References = {
  sites: Site[];
  categories: RefRow[];
  ppe: RefRow[];
  templates: RefRow[];
  permit_types: RefRow[];
};
export type Config = {
  checks: { code: string; label: string; ok: boolean; blocking: boolean; message: string; fix: string }[];
  settings: { key: string; code: string; label: string; type: string; section: string; value: unknown }[];
  next_incident: string;
  admin: boolean;
  reference: boolean;
};

export const me = (entity: number) => get<Me>("me", { entity });
export const dashboard = (entity: number, year?: string) => get<Kpis>("dashboard", { entity, year });
export const references = (entity: number) => get<References>("references", { entity });
export const incidents = (entity: number, p: Params = {}) => get<IncidentRow[]>("incidents", { entity, ...p });
export const incident = (id: string) => request<IncidentDetail>("GET", `/ohs/incidents/${encodeURIComponent(id)}`);
export const hazards = (entity: number, site?: string) => get<HazardRow[]>("hazards", { entity, site });
export const actions = (entity: number, status?: string) => get<ActionRow[]>("actions", { entity, status });
export const ppeIssues = (entity: number, p: Params = {}) => get<PpeRow[]>("ppe", { entity, ...p });
export const inspections = (entity: number, status?: string) => get<InspectionRow[]>("inspections", { entity, status });
export const permits = (entity: number, status?: string) => get<PermitRow[]>("permits", { entity, status });
export const config = (entity: number) => get<Config>("config", { entity });
