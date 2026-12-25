import "server-only";

import { request } from "./api";

/** Module 35 Maintenance — rows of modules/maintenance/api/serializers.py. */
const BASE = "/maintenance";

export type List<T> = { data: T[]; total: number; limit: number; offset: number };

export type WoStatus = "draft" | "planned" | "in_progress" | "on_hold" | "done" | "validated" | "cancelled";
export type WoAction =
  "update" | "plan" | "start" | "hold" | "resume" | "record" | "complete" | "validate" | "reopen" | "cancel";

export type WorkOrderRow = {
  id: string;
  entity_id: number;
  number: string;
  kind: "corrective" | "preventive" | "regulatory" | "improvement";
  title: string;
  status: WoStatus;
  priority: "low" | "normal" | "high" | "urgent";
  due_on: string | null;
  planned_start: string | null;
  equipment_id: string | null;
  equipment_label: string | null;
  technician_id: number | null;
  technician_name: string | null;
  stops_equipment: boolean;
  overdue: boolean;
  created_at: string;
  allowed_actions: WoAction[];
};

export type Operation = {
  id: string;
  order: number;
  label: string;
  mandatory: boolean;
  expects_measure: boolean;
  done: boolean;
  measure: string;
  result_note: string;
};

export type WorkOrderDetail = WorkOrderRow & {
  description: string;
  started_at: string | null;
  finished_at: string | null;
  downtime_minutes: number | null;
  report: string;
  external_cost: string;
  contractor: string;
  inspection_result: string;
  certificate_ref: string;
  hold_reason: string;
  cancel_reason: string;
  reopen_reason: string;
  operations: Operation[];
  labor: { id: string; technician_name: string; work_date: string; minutes: number; cost: string }[];
  part_usages: { id: string; part_code: string; part_name: string; quantity: string; cost: string }[];
  costs: { labor: string; parts: string; external: string; total: string };
  request_id: string | null;
};

export type EquipmentRow = {
  id: string;
  code: string;
  name: string;
  type_id: number;
  type_label: string;
  site_id: string;
  site_name: string;
  location_name: string | null;
  criticality: "A" | "B" | "C";
  status: "in_service" | "down" | "out_of_service" | "scrapped";
  status_reason: string;
  manufacturer: string;
  model_ref: string;
  serial_number: string;
  commissioned_on: string | null;
  warranty_until: string | null;
};

export type EquipmentDetail = EquipmentRow & {
  meters: { id: string; name: string; unit: string; current_value: string; last_read_at: string | null }[];
  open_work_orders: number;
};

export type RequestRow = {
  id: string;
  number: string;
  equipment_id: string | null;
  equipment_label: string | null;
  description: string;
  urgency: "low" | "normal" | "high" | "stopped";
  status: "new" | "converted" | "rejected";
  reject_reason: string;
  work_order_id: string | null;
  work_order_number: string | null;
  requester_name: string | null;
  created_at: string;
  allowed_actions: ("accept" | "reject")[];
};

export type Ref = { id: number; code: string; label: string; is_active: boolean };
export type References = {
  "equipment-types": (Ref & { prefix: string })[];
  "failure-modes": Ref[];
  "failure-causes": Ref[];
  remedies: Ref[];
};
export type SiteRow = { id: string; code: string; name: string; unit_name: string };
export type Backlog = {
  open: number;
  overdue: number;
  by_status: Record<string, number>;
  by_priority: Record<string, number>;
};

const qs = (params: Record<string, string | number | undefined>) => {
  const p = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) if (v !== undefined && v !== "") p.set(k, String(v));
  return p.toString();
};

export const workOrders = (params: Record<string, string | number | undefined>) =>
  request<List<WorkOrderRow>>("GET", `${BASE}/work-orders?${qs(params)}`);
export const workOrder = (id: string) =>
  request<WorkOrderDetail>("GET", `${BASE}/work-orders/${encodeURIComponent(id)}`);
export const equipmentList = (params: Record<string, string | number | undefined>) =>
  request<List<EquipmentRow>>("GET", `${BASE}/equipment?${qs(params)}`);
export const equipment = (id: string) => request<EquipmentDetail>("GET", `${BASE}/equipment/${encodeURIComponent(id)}`);
export const equipmentHistory = (id: string) =>
  request<{ work_orders: WorkOrderRow[] }>("GET", `${BASE}/equipment/${encodeURIComponent(id)}/history`);
export const requests = (params: Record<string, string | number | undefined>) =>
  request<List<RequestRow>>("GET", `${BASE}/requests?${qs(params)}`);
export const references = (entity: number) => request<References>("GET", `${BASE}/references?entity=${entity}`);
export const sites = (entity: number) => request<List<SiteRow>>("GET", `${BASE}/sites?entity=${entity}&limit=200`);
export const backlog = (entity: number) => request<Backlog>("GET", `${BASE}/reports/backlog?entity=${entity}`);

export const STATUS_TONE: Record<WoStatus, "neutral" | "brand" | "info" | "warning" | "success" | "danger"> = {
  draft: "neutral",
  planned: "info",
  in_progress: "brand",
  on_hold: "warning",
  done: "success",
  validated: "success",
  cancelled: "neutral",
};
export const EQUIPMENT_TONE = {
  in_service: "success",
  down: "danger",
  out_of_service: "warning",
  scrapped: "neutral",
} as const;

/* ---- configuration screens ---- */
export type EquipmentTypeRef = Ref & { prefix: string; default_criticality: string; meter_unit: string };
export type SparePartRow = {
  id: string;
  code: string;
  name: string;
  unit: string;
  unit_cost: string;
  is_active: boolean;
};
export type TaskListRow = {
  id: string;
  name: string;
  estimated_minutes: number;
  is_active: boolean;
  steps: { order: number; label: string; mandatory: boolean; expects_measure: boolean }[];
};
export type PlanRow = {
  id: string;
  name: string;
  kind: "preventive" | "regulatory";
  equipment_label: string;
  trigger: "calendar" | "meter" | "both";
  interval_days: number | null;
  task_list_id: string | null;
  next_due_on: string | null;
  is_active: boolean;
};
export const spareParts = (entity: number) =>
  request<List<SparePartRow>>("GET", `${BASE}/spare-parts?entity=${entity}&limit=500`);
export const taskLists = (entity: number) =>
  request<List<TaskListRow>>("GET", `${BASE}/task-lists?entity=${entity}&limit=200`);
export const plans = (entity: number) =>
  request<List<PlanRow>>("GET", `${BASE}/plans?entity=${entity}&active=all&limit=500`);
export const units = (entity: number) =>
  request<{ data: { id: number; name: string }[] }>("GET", `/units?entity=${entity}`);
