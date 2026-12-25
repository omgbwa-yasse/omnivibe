import "server-only";

import { request } from "./api";

/** Module 118 Audit interne — rows of modules/internal_audit/api/serializers.py. */
export type List<T> = { data: T[]; total: number };
export type AuditStatus = "planned" | "fieldwork" | "reporting" | "issued" | "closed" | "cancelled";
export type Opinion = "satisfactory" | "needs_improvement" | "unsatisfactory";
export type Severity = "major" | "minor" | "observation" | "opportunity";
export type CheckResult = "pending" | "conform" | "nonconform" | "observation" | "na";
export type ActionStatus = "open" | "implemented" | "verified";
export type RiskLevel = "low" | "medium" | "high" | "critical";
export type AuditAction =
  | "update"
  | "team"
  | "cancel"
  | "start"
  | "check"
  | "finding"
  | "opinion"
  | "draft"
  | "nc"
  | "verify"
  | "respond"
  | "action"
  | "issue"
  | "close"
  | "note";

export type AuditRow = {
  id: string;
  entity_id: number;
  number: string;
  type_id: number;
  type_label: string;
  area_id: number | null;
  area_label: string | null;
  plan_year: number | null;
  unit_name: string | null;
  title: string;
  status: AuditStatus;
  opinion: Opinion | "";
  lead_id: number;
  lead_name: string | null;
  auditee_id: number | null;
  auditee_name: string | null;
  planned_start: string | null;
  planned_end: string | null;
  started_on: string | null;
  drafted_on: string | null;
  response_due_on: string | null;
  issued_on: string | null;
  closed_on: string | null;
};

export type ActionItem = {
  id: string;
  description: string;
  owner_id: number;
  owner: string | null;
  due_on: string;
  status: ActionStatus;
  implemented_on: string | null;
  evidence: string;
  verified_on: string | null;
  verified_by: string | null;
  review_note: string;
  can_implement: boolean;
  can_verify: boolean;
};

export type FindingRow = {
  id: string;
  ref: string;
  title: string;
  severity: Severity;
  condition: string;
  criteria: string;
  cause: string;
  effect: string;
  recommendation: string;
  test_item_id: string | null;
  agreed: boolean | null;
  response: string;
  response_by: string | null;
  response_at: string | null;
  nc_reference: string;
  actions: ActionItem[];
};

export type AuditDetail = AuditRow & {
  plan_id: string | null;
  unit_id: number | null;
  objectives: string;
  scope: string;
  criteria: string;
  conclusion: string;
  cancel_reason: string;
  team: { id: number; name: string | null }[];
  checks: {
    id: string;
    order: number;
    question: string;
    reference: string;
    result: CheckResult;
    notes: string;
    tested_by: string | null;
    tested_at: string | null;
  }[];
  findings: FindingRow[];
  notes: { id: string; at: string; author: string | null; text: string; automatic: boolean }[];
  working_papers: boolean;
  allowed_actions: AuditAction[];
};

export type FollowUpRow = ActionItem & {
  audit_id: string;
  number: string;
  audit_title: string;
  finding_ref: string;
  finding_title: string;
  severity: Severity;
  overdue: boolean;
};

export type AuditRefs = {
  types: {
    id: number;
    code: string;
    label: string;
    labels: Record<string, string>;
    prefix: string;
    standard: string;
    checklist: string[];
    is_active: boolean;
  }[];
  areas: {
    id: number;
    code: string;
    label: string;
    labels: Record<string, string>;
    risk: RiskLevel;
    unit_id: number | null;
    owner_id: number | null;
    cycle_months: number | null;
    last_audit_on: string | null;
    description: string;
    is_active: boolean;
    next_due: string | null;
  }[];
  plans: {
    id: string;
    year: number;
    title: string;
    status: "draft" | "approved";
    approved_at: string | null;
    approved_by: string | null;
    audits: number;
  }[];
  rights: Record<"view" | "audit" | "manage" | "report" | "admin", boolean>;
};

export type PlanReport = {
  year: number;
  plan: string | null;
  plan_status: "draft" | "approved" | null;
  planned: number;
  done: number;
  completion: number;
  by_status: Partial<Record<AuditStatus, number>>;
  unplanned: number;
};
export type ActionsReport = {
  open: number;
  overdue: number;
  implemented: number;
  verified: number;
  due: number;
  on_time: number;
  on_time_rate: number;
};
export type CoverageReport = {
  areas: {
    id: number;
    code: string;
    label: string;
    risk: RiskLevel;
    unit: string | null;
    last_audit_on: string | null;
    next_due: string | null;
    overdue: boolean;
    never: boolean;
  }[];
  total: number;
  overdue: number;
  never: number;
};

const qs = (p: Record<string, string | number | undefined>) =>
  new URLSearchParams(
    Object.entries(p).filter(([, v]) => v !== undefined && v !== "") as [string, string][],
  ).toString();

const BASE = "/internal-audit";
export const auditList = (p: Record<string, string | number | undefined>) =>
  request<List<AuditRow>>("GET", `${BASE}/audits?${qs(p)}`);
export const auditDetail = (id: string) => request<AuditDetail>("GET", `${BASE}/audits/${encodeURIComponent(id)}`);
export const auditRefs = (entity: number) => request<AuditRefs>("GET", `${BASE}/references?entity=${entity}`);
export const followUp = (p: Record<string, string | number | undefined>) =>
  request<FollowUpRow[]>("GET", `${BASE}/actions?${qs(p)}`);
export const planReport = (entity: number, year?: number) =>
  request<PlanReport>("GET", `${BASE}/reports/plan?${qs({ entity, year })}`);
export const actionsReport = (entity: number) =>
  request<ActionsReport>("GET", `${BASE}/reports/actions?entity=${entity}`);
export const coverageReport = (entity: number) =>
  request<CoverageReport>("GET", `${BASE}/reports/coverage?entity=${entity}`);

export const STATUS_TONE: Record<AuditStatus, "neutral" | "brand" | "info" | "warning" | "success"> = {
  planned: "info",
  fieldwork: "brand",
  reporting: "warning",
  issued: "success",
  closed: "neutral",
  cancelled: "neutral",
};
export const SEVERITY_TONE: Record<Severity, "danger" | "warning" | "info" | "neutral"> = {
  major: "danger",
  minor: "warning",
  observation: "info",
  opportunity: "neutral",
};
export const RISK_TONE: Record<RiskLevel, "neutral" | "info" | "warning" | "danger"> = {
  low: "neutral",
  medium: "info",
  high: "warning",
  critical: "danger",
};

// ── Add-ons: documents, time, risk register, committee ───────────────────────────────────
export type AuditDocumentRow = {
  id: string;
  title: string;
  size: number;
  content_type: string;
  finding_id: string | null;
  uploaded_by: string | null;
  created_at: string;
};
export type TimeActivity = "planning" | "fieldwork" | "reporting" | "followup" | "other";
export type AuditTime = {
  summary: {
    budget: string | null;
    spent: string;
    used_rate: number | null;
    by_activity: Partial<Record<TimeActivity, string>>;
  };
  data: { id: string; date: string; hours: string; activity: TimeActivity; note: string; auditor: string | null }[];
};
export type RiskTreatment = "reduce" | "accept" | "transfer" | "avoid";
export type RiskItemRow = {
  id: string;
  code: string;
  title: string;
  description: string;
  area_id: number | null;
  area_label: string | null;
  owner_id: number | null;
  owner: string | null;
  likelihood: number;
  impact: number;
  score: number;
  controls: string;
  residual_likelihood: number;
  residual_impact: number;
  residual_score: number;
  treatment: RiskTreatment;
  assessed_on: string | null;
  is_active: boolean;
};
export type CommitteeMeetingRow = {
  id: string;
  date: string;
  title: string;
  status: "planned" | "held";
  attendees: string;
  agenda: string;
  minutes: string;
  decisions: string;
  audits: { id: string; number: string; title: string; opinion: Opinion | "" }[];
};

export const auditDocuments = (id: string) =>
  request<{ data: AuditDocumentRow[] }>("GET", `${BASE}/audits/${encodeURIComponent(id)}/documents`);
export const auditTime = (id: string) => request<AuditTime>("GET", `${BASE}/audits/${encodeURIComponent(id)}/time`);
export const riskRegister = (entity: number, all = false) =>
  request<{ data: RiskItemRow[]; heat_map: number[][] }>("GET", `${BASE}/risks?${qs({ entity, all: all ? 1 : "" })}`);
export const committeeMeetings = (entity: number) =>
  request<{ data: CommitteeMeetingRow[] }>("GET", `${BASE}/committee?entity=${entity}`);

/** Residual score → tone of the heat map (1–4 low, 5–9 medium, 10–15 high, 16–25 critical). */
export const scoreLevel = (score: number): RiskLevel =>
  score >= 16 ? "critical" : score >= 10 ? "high" : score >= 5 ? "medium" : "low";
