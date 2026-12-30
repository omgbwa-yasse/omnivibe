import "server-only";

import type { Tone } from "./labels";
import { request } from "./api";

/** Module 33 Présences et congés: types and reads (modules/attendance/api). */

type Params = Record<string, string | number | undefined>;
const qs = (p: Params) => {
  const q = new URLSearchParams();
  for (const [k, v] of Object.entries(p)) if (v !== undefined && v !== "") q.set(k, String(v));
  return q.toString();
};
const get = <T>(path: string, p: Params = {}) => request<T>("GET", `/attendance/${path}?${qs(p)}`);

export type LeaveStatus =
  "draft" | "submitted" | "manager_approved" | "approved" | "rejected" | "cancel_requested" | "cancelled";

export const LEAVE_TONE: Record<LeaveStatus, Tone> = {
  draft: "neutral",
  submitted: "info",
  manager_approved: "brand",
  approved: "success",
  rejected: "danger",
  cancel_requested: "warning",
  cancelled: "neutral",
};

export type Punch = { id: string; at: string; day: string; direction: "in" | "out"; source: string; note: string };
export type Day = {
  date: string;
  status: string;
  planned_minutes: number;
  worked_minutes: number;
  absence_minutes: number;
  late_minutes: number;
  early_minutes: number;
  overtime_minutes: number;
  night_minutes: number;
  absence_type_code: string | null;
  is_holiday: boolean;
};
export type BalanceFig = {
  absence_type: string;
  absence_type_name: string;
  unit: string;
  period_start: string;
  period_end: string;
  earned: string;
  taken: string;
  balance: string;
  pending: string;
  available: string;
};
export type LeaveRow = {
  id: string;
  number: string;
  employee_id: string;
  employee_name: string;
  absence_type_code: string;
  absence_type_name: string;
  color: string;
  starts_on: string;
  ends_on: string;
  start_afternoon: boolean;
  end_morning: boolean;
  days: string;
  reason?: string;
  status: LeaveStatus;
  has_attachment: boolean;
  allowed_actions: string[];
};
export type AbsenceTypeOpt = { id: string; code: string; name: string; unit: string; requires_attachment: boolean };
export type Timesheet = {
  id: string;
  employee_id: string;
  employee_name: string;
  employee_number: string;
  status: string;
  totals: Record<string, number | string>;
  forced_reason: string;
};
export type Me = {
  employee: { id: string; name: string; number: string } | null;
  today?: Punch[];
  days?: Day[];
  balances?: BalanceFig[];
  requests?: LeaveRow[];
  timesheet?: Timesheet;
  absence_types?: AbsenceTypeOpt[];
};
export type Anomaly = {
  id: string;
  employee_id: string;
  employee_name: string;
  date: string;
  kind: string;
  status: string;
  minutes: number;
};
export type Overtime = {
  id: string;
  employee_name: string;
  date: string;
  rule_name: string;
  minutes: number;
  status: string;
};
export type Movement = {
  id: string;
  employee_name: string;
  absence_type_code: string;
  kind: string;
  days: string;
  on: string;
  reason: string;
  approved: boolean;
};
export type Period = {
  id: string;
  starts_on: string;
  ends_on: string;
  status: "open" | "closed";
  closed_at: string | null;
};
export type Schedule = {
  id: string;
  code: string;
  name: string;
  kind: string;
  is_default: boolean;
  is_active: boolean;
  weekly_minutes: number;
  slots: { week: number; weekday: number; starts_at: string; ends_at: string; break_minutes: number }[];
};
export type Holiday = { id: string; date: string; name: string; paid: boolean; half_day: boolean; from_pack: boolean };
export type RefRow = { id: string; code?: string; is_active?: boolean; is_system?: boolean; [k: string]: unknown };
export type Team = {
  employees: { id: string; name: string }[];
  absences: {
    employee_id: string;
    employee: string;
    name: string;
    color: string;
    starts_on: string;
    ends_on: string;
    status: string;
  }[];
  conflicts: string[];
};
type PageOf<T> = { data: T[]; total: number };

export const me = (entity: number) => get<Me>("me", { entity });
export const leaveRequests = (p: Params) => get<PageOf<LeaveRow>>("requests", p);
export const anomalies = (entity: number) => get<PageOf<Anomaly>>("anomalies", { entity, limit: 100 });
export const overtime = (entity: number) => get<PageOf<Overtime>>("overtime", { entity, limit: 100 });
export const adjustments = (entity: number) => get<Movement[]>("adjustments", { entity });
export const periods = (entity: number) => get<Period[]>("periods", { entity });
export const timesheets = (id: string) => get<Timesheet[]>(`periods/${id}/timesheets`);
export const schedules = (entity: number) => get<Schedule[]>("schedules", { entity });
export const holidays = (entity: number, year: number) => get<Holiday[]>("holidays", { entity, year });
export const references = (kind: "absence-types" | "accrual-rules" | "overtime-rules", entity: number) =>
  get<RefRow[]>(kind, { entity });
export const team = (entity: number, from: string, to: string) => get<Team>("team", { entity, from, to });
export const report = (name: string, p: Params) => get<unknown>(`reports/${name}`, p);

export const minutes = (m: number | string | undefined) => {
  const n = Number(m ?? 0);
  return `${Math.floor(n / 60)} h ${String(n % 60).padStart(2, "0")}`;
};

/** F25 — attendance sheet of a unit for one day. */
export type SheetRow = {
  employee_id: string;
  name: string;
  number: string;
  planned_in: string;
  planned_out: string;
  started: boolean;
  ended: boolean;
  shift: string;
  source: "schedule" | "shift";
  holiday: string;
  on_leave: boolean;
  in: string;
  out: string;
  punches: { at: string; direction: "in" | "out" }[];
  status: string;
  locked: "" | "closed" | "self" | "several";
};
export type Sheet = {
  date: string;
  unit_id: number;
  units: { id: number; name: string }[];
  closed: boolean;
  rows: SheetRow[];
};
export const sheet = (entity: number, date?: string, unit?: string) => get<Sheet>("sheet", { entity, date, unit });
