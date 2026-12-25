import "server-only";

import type { Tone } from "./labels";
import { request } from "./api";

/** Module 78 Planning d'équipes: types and reads (modules/shifts/api). */

type Params = Record<string, string | number | undefined>;
const qs = (p: Params) => {
  const q = new URLSearchParams();
  for (const [k, v] of Object.entries(p)) if (v !== undefined && v !== "") q.set(k, String(v));
  return q.toString();
};
const get = <T>(path: string, p: Params = {}) => request<T>("GET", `/shifts/${path}?${qs(p)}`);

export type RosterStatus = "draft" | "published" | "locked";
export const ROSTER_TONE: Record<RosterStatus, Tone> = { draft: "neutral", published: "success", locked: "brand" };
export type SwapStatus = "requested" | "accepted" | "approved" | "rejected" | "cancelled";
export const SWAP_TONE: Record<SwapStatus, Tone> = {
  requested: "info",
  accepted: "brand",
  approved: "success",
  rejected: "danger",
  cancelled: "neutral",
};

export type ShiftRow = {
  id: string;
  roster_id: string;
  employee_id: string;
  employee_name: string;
  date: string;
  shift_type_id: string | null;
  shift_type_code: string;
  color: string;
  post_id: string | null;
  post_name: string;
  start: string;
  end: string;
  break_minutes: number;
  kind: "work" | "on_call";
  status: "planned" | "cancelled";
  note: string;
  minutes: number;
};
export type SwapRow = {
  id: string;
  shift_id: string;
  their_shift_id: string | null;
  requester_name: string;
  colleague_name: string;
  date: string;
  their_date: string | null;
  status: SwapStatus;
  note: string;
  decision_note: string;
  created_at: string;
  allowed_actions: string[];
};
export type Roster = {
  id: string;
  unit_id: number;
  unit_name: string;
  name: string;
  starts_on: string;
  ends_on: string;
  status: RosterStatus;
  published_at: string | null;
  locked_at: string | null;
  reopen_reason: string;
};
export type Issue = {
  shift_id: string;
  employee: string;
  date: string;
  level: "blocking" | "warning";
  code: string;
  message: string;
};
export type Grid = {
  roster: Roster;
  from: string;
  to: string;
  employees: { id: string; name: string; number: string }[];
  shifts: ShiftRow[];
  issues: Issue[];
  can_plan: boolean;
  can_publish: boolean;
  can_lock: boolean;
};
export type Me = {
  employee: { id: string; name: string; unit_id: number } | null;
  shifts?: ShiftRow[];
  swaps?: SwapRow[];
};
export type Colleague = { id: string; name: string; shifts: { id: string; date: string; label: string }[] };
export type ShiftType = {
  id: string;
  code: string;
  name: string;
  starts_at: string;
  ends_at: string;
  break_minutes: number;
  color: string;
  kind: "work" | "on_call";
  is_active: boolean;
  is_system: boolean;
  minutes: number;
};
export type Post = {
  id: string;
  code: string;
  name: string;
  unit_id: number;
  unit_name: string;
  qualification: string;
  is_active: boolean;
};
export type Team = {
  id: string;
  code: string;
  name: string;
  unit_id: number;
  unit_name: string;
  is_active: boolean;
  members: { employee_id: string; name: string; cycle_offset: number }[];
};
export type Cycle = {
  id: string;
  code: string;
  name: string;
  starts_on: string | null;
  is_active: boolean;
  days: { index: number; shift_type_id: string | null; shift_type_code: string }[];
};
export type Requirement = {
  id: string;
  post_id: string;
  post_name: string;
  shift_type_id: string;
  shift_type_code: string;
  weekday: number;
  headcount: number;
};

export const me = (entity: number) => get<Me>("me", { entity });
export const colleagues = (entity: number) => get<Colleague[]>("colleagues", { entity });
export const rosters = (entity: number) => get<Roster[]>("rosters", { entity });
export const grid = (id: string, from?: string, check = false) =>
  get<Grid>(`rosters/${encodeURIComponent(id)}/grid`, { from, check: check ? "true" : undefined });
export const swapsToApprove = (entity: number) => get<SwapRow[]>("swaps", { entity, scope: "to_approve" });
export const shiftTypes = (entity: number) => get<ShiftType[]>("shift-types", { entity });
export const posts = (entity: number) => get<Post[]>("posts", { entity });
export const teams = (entity: number) => get<Team[]>("teams", { entity });
export const cycles = (entity: number) => get<Cycle[]>("cycles", { entity });
export const requirements = (entity: number) => get<Requirement[]>("requirements", { entity });
export const report = (name: string, p: Params) => get<unknown>(`reports/${name}`, p);

export const hm = (m: number | undefined) => (m ? `${Math.floor(m / 60)} h ${String(m % 60).padStart(2, "0")}` : "—");

/** Monday of the week containing `iso` (local date, YYYY-MM-DD). */
export function mondayOf(iso: string): string {
  const d = new Date(`${iso}T12:00:00`);
  d.setDate(d.getDate() - ((d.getDay() + 6) % 7));
  return d.toISOString().slice(0, 10);
}
export function addDays(iso: string, n: number): string {
  const d = new Date(`${iso}T12:00:00`);
  d.setDate(d.getDate() + n);
  return d.toISOString().slice(0, 10);
}
