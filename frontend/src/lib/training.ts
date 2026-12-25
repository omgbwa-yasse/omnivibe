import "server-only";

import type { Tone } from "./labels";
import { request } from "./api";

/** Module 129 Formation et compétences: types and reads (modules/training/api). */

type Params = Record<string, string | number | undefined>;
const qs = (p: Params) => {
  const q = new URLSearchParams();
  for (const [k, v] of Object.entries(p)) if (v !== undefined && v !== "") q.set(k, String(v));
  return q.toString();
};
const get = <T>(path: string, p: Params = {}) => request<T>("GET", `/training/${path}?${qs(p)}`);

export type SessionStatus = "draft" | "open" | "confirmed" | "held" | "closed" | "cancelled";
export const SESSION_TONE: Record<SessionStatus, Tone> = {
  draft: "neutral",
  open: "info",
  confirmed: "brand",
  held: "warning",
  closed: "success",
  cancelled: "danger",
};
export const ENROLLMENT_TONE: Record<string, Tone> = {
  registered: "brand",
  waitlisted: "warning",
  withdrawn: "neutral",
  passed: "success",
  failed: "danger",
  no_show: "danger",
};
export const QUALIFICATION_TONE: Record<string, Tone> = { valid: "success", expired: "danger", revoked: "neutral" };
export const NEED_TONE: Record<string, Tone> = {
  requested: "info",
  manager_ok: "brand",
  approved: "success",
  planned: "brand",
  done: "success",
  rejected: "danger",
};

export type Session = {
  id: string;
  number: string;
  course_id: string;
  course_name: string;
  starts_on: string;
  ends_on: string;
  place: string;
  capacity_min: number;
  capacity_max: number;
  status: SessionStatus;
  registered: number;
  waitlisted: number;
};
export type Enrollment = {
  id: string;
  employee_id: string;
  employee: string;
  number: string;
  status: string;
  attendance_rate: string | null;
  score: string | null;
  hours: string;
  certificate: { id: string; number: string } | null;
  session?: Session;
  attendance?: Record<string, string>;
};
export type Qualification = {
  id: string;
  code: string;
  name: string;
  obtained_on: string;
  expires_on: string | null;
  status: string;
  proof: string;
  revoked_reason: string;
  employee_id?: string;
  employee?: string;
  number?: string;
};
export type Need = {
  id: string;
  course_id: string | null;
  course: string | null;
  skill: string | null;
  target_level: number | null;
  qualification: string | null;
  origin: string;
  status: string;
  priority: number;
  reason: string;
  decision_note: string;
  created_at: string;
  employee_id?: string;
  employee?: string;
};
export type Gap = {
  skill_id: string;
  skill: string;
  code: string;
  required: number;
  held: number;
  gap: number;
  critical: boolean;
};
export type Gaps = {
  job: string | null;
  skills: Gap[];
  missing_qualifications: { code: string; name: string; blocking: boolean }[];
};
export type EmployeeSkill = { skill_id: string; skill: string; family: string; level: number; assessed_on: string };
export type Evaluation = {
  id: string;
  kind: "reaction" | "follow_up";
  due_on: string;
  course: string;
  employee: string;
  submitted_at: string | null;
  average: string | null;
};
export type DevPlan = {
  id: string;
  title: string;
  starts_on: string;
  ends_on: string | null;
  status: string;
  actions: {
    id: string;
    kind: string;
    label: string;
    due_on: string | null;
    status: string;
    target_level: number | null;
  }[];
};
export type Me = {
  employee: { id: string; name: string; number: string; job: string | null } | null;
  rights: { manage: boolean; report: boolean; reference: boolean; admin: boolean; assess: boolean };
  evaluations: Evaluation[];
  enrollments?: Enrollment[];
  qualifications?: Qualification[];
  skills?: EmployeeSkill[];
  gaps?: Gaps;
  needs?: Need[];
  plans?: DevPlan[];
  open_sessions?: Session[];
  self_service?: boolean;
};
export type Skill = {
  id: string;
  code: string;
  name: string;
  family_id: string;
  family: string;
  description: string;
  external_uri: string;
  is_active: boolean;
};
export type SkillsData = {
  scales: { id: string; code: string; name: string; levels: { rank: number; name: string }[] }[];
  families: { id: string; code: string; name: string; scale_id: string }[];
  skills: Skill[];
};
export type Course = {
  id: string;
  code: string;
  name: string;
  category_id: string | null;
  category: string | null;
  internal: boolean;
  provider_id: string | null;
  provider: string | null;
  modality: string;
  hours: string;
  objectives: string;
  program: string;
  prerequisites: string;
  audience: string;
  cost_per_participant: string;
  attendance_threshold: number | null;
  pass_mark: string | null;
  qualification_type_id: string | null;
  qualification_type: string | null;
  visible: boolean;
  is_active: boolean;
  skills: { skill_id: string; skill: string; level: number }[];
};
export type Catalog = {
  courses: Course[];
  categories: { id: string; code: string; name: string; color: string }[];
  providers: {
    id: string;
    code: string;
    name: string;
    contact: string;
    accreditation_number: string;
    accreditation_until: string | null;
  }[];
  trainers: { id: string; label: string; internal: boolean }[];
  forms: { id: string; code: string; name: string; kind: string }[];
  manage: boolean;
};
export type SessionDetail = Session & {
  manage: boolean;
  course: Course;
  cancel_reason: string;
  trainers: { id: string; label: string }[];
  slots: { id: string; date: string; part: "am" | "pm"; hours: string }[];
  enrollments: Enrollment[];
  costs: { id: string; nature: string; planned: string; actual: string; funder: string; funded: string }[];
};
export type QType = {
  id: string;
  code: string;
  name: string;
  validity_months: number | null;
  notice_days: number | null;
  recycling_course_id: string | null;
  blocking: boolean;
  source: string;
  verify: boolean;
  is_active: boolean;
  is_system: boolean;
  job_ids: string[];
};
export type Plan = { id: string; year: number; status: "draft" | "approved" | "closed"; budget: string };
export type PlanDetail = Plan & {
  report: Record<string, string | number>[];
  lines: { id: string; course: string; course_id: string; seats: number; budget: string; note: string }[];
};
export type Job = {
  id: string;
  code: string;
  name: string;
  requirements: { skill_id: string; skill: string; level: number; critical: boolean }[];
  qualifications: string[];
};
export type Matrix = {
  skills: { id: string; code: string; name: string }[];
  rows: {
    employee_id: string;
    name: string;
    job: string;
    cells: Record<string, { level: number; required: number | null; critical: boolean; gap: number }>;
  }[];
};
export type Assessment = {
  id: string;
  employee_id: string;
  employee: string;
  skill_id: string;
  skill: string;
  level: number;
  source: string;
  status: string;
  assessed_on: string;
  comment: string;
};
export type Report = { columns: string[]; rows: Record<string, string | number | boolean | null>[] };
export type Config = {
  checks: { code: string; label: string; ok: boolean; blocking: boolean; message: string; fix: string }[];
  settings: { key: string; code: string; label: string; type: string; section: string; value: unknown }[];
  next_session: string;
  next_certificate: string;
  admin: boolean;
  reference: boolean;
};

export const me = (entity: number) => get<Me>("me", { entity });
export const skills = (entity: number) => get<SkillsData>("skills", { entity });
export const jobs = (entity: number) => get<Job[]>("jobs", { entity });
export const matrix = (entity: number) => get<Matrix>("skills/matrix", { entity });
export const assessments = (entity: number) => get<Assessment[]>("assessments", { entity });
export const catalog = (entity: number) => get<Catalog>("courses", { entity });
export const sessions = (entity: number, p: Params = {}) =>
  get<{ sessions: Session[]; manage: boolean }>("sessions", { entity, ...p });
export const sessionDetail = (id: string) => get<SessionDetail>(`sessions/${encodeURIComponent(id)}`);
export const qtypes = (entity: number) => get<QType[]>("qualification-types", { entity });
export const qualifications = (entity: number, days?: string) =>
  get<{
    qualifications: Qualification[];
    missing: { employee: string; number: string; qualification: string; blocking: boolean }[];
  }>("qualifications", { entity, days });
export const needs = (entity: number, status?: string) => get<Need[]>("needs", { entity, status });
export const plans = (entity: number) => get<Plan[]>("plans", { entity });
export const planDetail = (id: string) => get<PlanDetail>(`plans/${encodeURIComponent(id)}`);
export const report = (entity: number, name: string, p: Params = {}) =>
  get<Report>(`reports/${encodeURIComponent(name)}`, { entity, ...p });
export const config = (entity: number) => get<Config>("config", { entity });
export const evaluation = (id: string) =>
  get<
    Evaluation & {
      questions: { code: string; text: string; kind: "score" | "text" }[];
      answers: Record<string, unknown>;
    }
  >(`evaluations/${encodeURIComponent(id)}`);

export const fileUrl = (path: string, as?: string) =>
  `/training/file?path=${encodeURIComponent(path)}${as ? `&as=${as}` : ""}`;

export type EmployeeTraining = {
  id: string;
  name: string;
  number: string;
  job: string | null;
  can_assess: boolean;
  skills: EmployeeSkill[];
  gaps: Gaps;
  assessments: Assessment[];
  qualifications: Qualification[];
  history: Record<string, string | number>[];
  plans: DevPlan[];
};
export const employeeTraining = (id: string) => get<EmployeeTraining>(`employees/${encodeURIComponent(id)}`);
