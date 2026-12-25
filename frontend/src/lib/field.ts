import "server-only";

import { request } from "./api";

/** Module 77 Interventions terrain — rows of modules/field_service/api/serializers.py. */
export type List<T> = { data: T[]; total: number };
export type FsStatus = "requested" | "scheduled" | "travelling" | "on_site" | "done" | "closed" | "cancelled";
export type Priority = "low" | "normal" | "high" | "urgent";
export type FsAction = "schedule" | "start_travel" | "arrive" | "complete" | "fail_visit" | "validate" | "cancel";

export type InterventionRow = {
  id: string;
  entity_id: number;
  number: string;
  title: string;
  priority: Priority;
  status: FsStatus;
  customer_id: string;
  customer_name: string;
  site_id: string;
  site_name: string;
  city: string;
  type_id: number;
  type_label: string;
  technician_id: number | null;
  technician_name: string | null;
  requester_name: string | null;
  wanted_by: string | null;
  scheduled_start: string | null;
  scheduled_end: string | null;
  attempts: number;
  arrived_far: boolean;
  allowed_actions: FsAction[];
  created_at: string;
};

export type ChecklistPoint = {
  key: string;
  label: string;
  kind: "bool" | "text" | "number";
  required: boolean;
  answer?: boolean | string | number | null;
};

export type InterventionDetail = InterventionRow & {
  description: string;
  source: string;
  site: {
    id: string;
    name: string;
    city: string;
    masked: boolean;
    address?: string;
    latitude?: string | null;
    longitude?: string | null;
    access_notes?: string;
    phone?: string;
    customer_phone?: string;
  };
  travel_started_at: string | null;
  arrived_at: string | null;
  arrival: { latitude: string; longitude: string } | null;
  finished_at: string | null;
  report: string;
  checklist: ChecklistPoint[];
  parts: { id: string; label: string; quantity: string; unit_cost: string | null }[];
  signed_by: string;
  signature_image: string | null;
  signed_at: string | null;
  customer_absent_reason: string;
  report_hash: string;
  billable: boolean;
  invoice_ref: string;
  times: { travel_minutes: number | null; work_minutes: number | null };
  cancel_reason: string;
  closed_at: string | null;
  visits: {
    at: string;
    outcome: "done" | "failed";
    technician: string | null;
    reason: string | null;
    comment: string;
  }[];
};

export type TechnicianRow = {
  id: string;
  user_id: number;
  name: string;
  unit_id: number | null;
  unit_name: string | null;
  skills: string[];
  color: string;
  is_active: boolean;
};

export type TypeRow = {
  id: number;
  code: string;
  label: string;
  labels: Record<string, string>;
  prefix: string;
  kind: "corrective" | "preventive" | "installation" | "other";
  duration_minutes: number | null;
  skill: string;
  requires_signature: boolean;
  checklist: ChecklistPoint[];
  is_active: boolean;
  hourly_rate: string | null;
};

export type FieldRefs = {
  types: TypeRow[];
  reasons: { id: number; code: string; label: string }[];
  technicians: TechnicianRow[];
  rights: Record<"request" | "execute" | "view" | "dispatch" | "manage" | "report" | "admin", boolean>;
};

export type Slot = {
  id: string;
  number: string;
  title: string;
  status: FsStatus;
  priority: Priority;
  customer_name: string;
  site_name: string;
  city: string;
  type_label: string;
  start: string | null;
  end: string | null;
  wanted_by: string | null;
  attempts: number;
};

export type Planning = { day: string; technicians: (TechnicianRow & { slots: Slot[] })[]; queue: Slot[] };

export type SiteRow = {
  id: string;
  entity_id: number;
  customer_id: string;
  customer_name: string;
  name: string;
  address: string;
  city: string;
  latitude: string | null;
  longitude: string | null;
  access_notes: string;
  phone: string;
  is_active: boolean;
};

export type ServiceReport = {
  done: number;
  first_time_fix: number | null;
  on_time: number | null;
  avg_lead_hours: number | null;
  failed_visits: number;
  far_arrivals: number;
};

const qs = (p: Record<string, string | number | undefined>) =>
  new URLSearchParams(
    Object.entries(p).filter(([, v]) => v !== undefined && v !== "") as [string, string][],
  ).toString();

export const interventions = (p: Record<string, string | number | undefined>) =>
  request<List<InterventionRow>>("GET", `/field/interventions?${qs(p)}`);
export const intervention = (id: string) =>
  request<InterventionDetail>("GET", `/field/interventions/${encodeURIComponent(id)}`);
export const fieldRefs = (entity: number) => request<FieldRefs>("GET", `/field/references?entity=${entity}`);
export const planning = (entity: number, day?: string) =>
  request<Planning>("GET", `/field/planning?${qs({ entity, day })}`);
export const myDay = (day?: string) =>
  request<{ day: string; data: InterventionDetail[] }>("GET", `/field/my-day?${qs({ day })}`);
export const sites = (p: Record<string, string | number | undefined>) =>
  request<List<SiteRow>>("GET", `/field/sites?${qs(p)}`);
export const serviceReport = (entity: number) =>
  request<ServiceReport>("GET", `/field/reports/service?entity=${entity}`);
export const customers = (entity: number) =>
  request<{ data: { id: string; name: string }[] }>("GET", `/contacts?entity=${entity}&limit=200`)
    .then((r) => r.data)
    .catch(() => [] as { id: string; name: string }[]);
export const customerSites = (entity: number, customer: string) =>
  request<{ id: string; name: string; city: string }[]>("GET", `/field/customer-sites?${qs({ entity, customer })}`);

export const STATUS_TONE: Record<FsStatus, "neutral" | "brand" | "info" | "warning" | "success"> = {
  requested: "info",
  scheduled: "brand",
  travelling: "warning",
  on_site: "warning",
  done: "success",
  closed: "neutral",
  cancelled: "neutral",
};
export const PRIORITY_TONE: Record<Priority, "neutral" | "info" | "warning" | "danger"> = {
  low: "neutral",
  normal: "info",
  high: "warning",
  urgent: "danger",
};
