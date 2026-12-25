import "server-only";

import type { Tone } from "./labels";
import { request } from "./api";

/** Module 31 Dossiers RH: types and reads (modules/hr/api). */

export type EmployeeStatus = "draft" | "probation" | "active" | "suspended" | "left";

export const EMPLOYEE_STATUS_TONE: Record<EmployeeStatus, Tone> = {
  draft: "neutral",
  probation: "info",
  active: "success",
  suspended: "warning",
  left: "neutral",
};

export type EmployeeRow = {
  id: string;
  number: string;
  status: EmployeeStatus;
  full_name: string;
  last_name: string;
  first_names: string;
  sex: string;
  birth_date: string | null;
  nationality: string;
  phone: string;
  work_email: string;
  employee_type_name: string;
  unit_name: string | null;
  job_name: string | null;
  hired_on: string | null;
  left_on: string | null;
  allowed_actions: string[];
  social_security_number?: string;
  address?: string;
};

export type ContractRow = {
  id: string;
  number: string;
  status: "draft" | "signed" | "active" | "terminated" | "cancelled";
  contract_type_name: string;
  job_name: string;
  unit_name: string;
  starts_on: string;
  ends_on: string | null;
  base_salary?: string;
  currency: string;
  probation_status: string;
  probation_end: string | null;
};

export type MovementRow = { id: string; kind: string; status: string; effective_on: string };
export type ExitRow = {
  id: string;
  reason_name: string;
  status: string;
  effective_on: string | null;
  notice_days: number | null;
};
export type DocumentRow = {
  id: string;
  document_type_name: string;
  original_name: string;
  expires_on: string | null;
  expired: boolean;
};
export type ChecklistRun = {
  id: string;
  kind: string;
  template_name: string;
  status: string;
  items: { id: string; label: string; due_on: string | null; done_on: string | null }[];
};

export type EmployeeOverview = {
  contracts: ContractRow[];
  current_contract_id: string | null;
  movements: MovementRow[];
  exits: ExitRow[];
  documents: DocumentRow[];
  missing_documents: { code: string; name: string; blocking: boolean }[] | string[];
  completeness: number | { rate: number };
  checklists: ChecklistRun[];
  dependents: DependentRow[] | null;
  emergency_contacts: { id: string; name: string; relation: string; phone: string }[];
  assignments: AssignmentRow[];
};

export type DependentRow = {
  id: string;
  relation: "spouse" | "child" | "other";
  last_name: string;
  first_names: string;
  birth_date: string | null;
  in_school: boolean;
  disabled: boolean;
};
export type AssignmentRow = {
  id: string;
  kind: "primary" | "acting" | "secondment";
  unit_name: string;
  position_title: string | null;
  job_name: string | null;
  starts_on: string;
  ends_on: string | null;
};

export type RefRow = {
  id: string;
  [field: string]: unknown;
  code?: string;
  name?: string;
  is_active?: boolean;
  category?: string;
  step?: string;
  minimum_salary?: string;
  currency?: string;
  effective_from?: string;
};

export type Dashboard = {
  headcount: { headcount: number };
  month: { entries: number; exits: number };
  turnover_12m: number;
  deadlines_30d: { kind: string; date: string; employee: string }[];
  incomplete_files: number;
  vacancies: number;
};

type List<T> = { data: T[]; total: number };

const qs = (params: Record<string, string | number | undefined>) => {
  const q = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) if (v !== undefined && v !== "") q.set(k, String(v));
  return q.toString();
};

export const listEmployees = (params: Record<string, string | number | undefined>) =>
  request<List<EmployeeRow>>("GET", `/hr/employees?${qs(params)}`);

export const getEmployee = (id: string) => request<EmployeeRow>("GET", `/hr/employees/${encodeURIComponent(id)}`);

export const employeeOverview = (id: string) =>
  request<EmployeeOverview>("GET", `/hr/employees/${encodeURIComponent(id)}/overview`);

export const hrDashboard = (entity: number) => request<Dashboard>("GET", `/hr/reports/dashboard?entity=${entity}`);

export const references = (entity: number, prefix: string) =>
  request<RefRow[]>("GET", `/hr/config/${prefix}?entity=${entity}`);

export type AmendmentRow = {
  id: string;
  number: string;
  kind: string;
  status: string;
  effective_on: string;
  base_salary: string | null;
  note: string;
};
export type SuspensionRow = {
  id: string;
  reason_name: string;
  starts_on: string;
  planned_end: string | null;
  ended_on: string | null;
  status: string;
};
export type ContractDetail = ContractRow & { amendments: AmendmentRow[]; suspensions: SuspensionRow[] };

export type QueueMovement = MovementRow & {
  employee_id: string;
  employee_name: string;
  created_by_name: string | null;
};
export type QueueExit = ExitRow & { employee_id: string; employee_name: string };

export const contractDetail = (id: string) => request<ContractDetail>("GET", `/hr/contracts/${encodeURIComponent(id)}`);

export const listMovements = (entity: number, status: string) =>
  request<{ data: QueueMovement[] } | QueueMovement[]>("GET", `/hr/movements?${qs({ entity, status })}`).then(rows);

export const listExits = (entity: number, status: string) =>
  request<{ data: QueueExit[] } | QueueExit[]>("GET", `/hr/exits?${qs({ entity, status })}`).then(rows);

export const hrReport = (entity: number, name: string, params: Record<string, string | undefined> = {}) =>
  request<unknown>("GET", `/hr/reports/${encodeURIComponent(name)}?${qs({ entity, ...params })}`);

export type RegisterData = {
  rows: Record<string, unknown>[];
  snapshots: { id: string; as_of: string; digest: string; valid: boolean }[];
};
export const hrRegister = (entity: number) => request<RegisterData>("GET", `/hr/register?entity=${entity}`);

function rows<T>(r: { data: T[] } | T[]): T[] {
  return Array.isArray(r) ? r : r.data;
}

/** URL of the file relay (app/hr/file/route.ts). */
export const hrFile = (path: string, params: Record<string, string | number> = {}) =>
  `/hr/file?${new URLSearchParams({ path, ...Object.fromEntries(Object.entries(params).map(([k, v]) => [k, String(v)])) })}`;

export type ScopeRow = {
  id: string;
  user: string;
  unit: string;
  include_children: boolean;
  valid_from: string | null;
  valid_until: string | null;
};
export const hrScopes = (entity: number) => request<ScopeRow[]>("GET", `/hr/config/scopes?entity=${entity}`);

export const checklistItems = (templateId: string) =>
  request<{ id: number; code: string; label: string; due_days: number }[]>(
    "GET",
    `/hr/config/checklist-templates/${encodeURIComponent(templateId)}/items`,
  );
