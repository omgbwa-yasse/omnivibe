import "server-only";

import { request } from "./api";

/** Module 117 Affaires juridiques — rows of modules/legal/api/serializers.py. */
export type List<T> = { data: T[]; total: number };
export type MatterStatus = "requested" | "open" | "suspended" | "closed" | "cancelled";
export type MatterKind = "litigation" | "pre_litigation" | "advice" | "regulatory";
export type Risk = "remote" | "possible" | "probable";
export type Outcome = "won" | "lost" | "settled" | "withdrawn" | "advice_given" | "dropped";
export type MatterAction =
  | "assign"
  | "update"
  | "note"
  | "party"
  | "hearing"
  | "deadline"
  | "cost"
  | "close"
  | "suspend"
  | "resume"
  | "reopen"
  | "cancel";

export type MatterRow = {
  id: string;
  entity_id: number;
  number: string;
  type_id: number;
  type_label: string;
  kind: MatterKind;
  title: string;
  status: MatterStatus;
  confidential: boolean;
  unit_name: string | null;
  owner_id: number | null;
  owner_name: string | null;
  requester_name: string | null;
  wanted_by: string | null;
  jurisdiction_id: number | null;
  jurisdiction_label: string | null;
  court_reference: string | null;
  our_role: "plaintiff" | "defendant" | "other" | null;
  claimed_amount: string | null;
  currency: string;
  risk: Risk | null;
  provision_amount: string | null;
  next_review_on: string | null;
  outcome: Outcome | "";
  outcome_amount: string | null;
  created_at: string;
  closed_at: string | null;
  inside: boolean;
  allowed_actions: MatterAction[];
};

export type HearingRow = {
  id: string;
  starts_at: string;
  kind: "hearing" | "pre_trial" | "deliberation" | "expertise" | "mediation";
  status: "scheduled" | "held" | "postponed" | "cancelled";
  room: string;
  jurisdiction: string | null;
  report: string;
  reason: string;
};

export type DeadlineRow = {
  id: string;
  title: string;
  kind: "appeal" | "opposition" | "cassation" | "submission" | "payment" | "other";
  due_on: string;
  rule: string | null;
  start_on: string | null;
  status: "open" | "done" | "dropped";
  owner: string | null;
  done_on: string | null;
  reason: string;
};

export type MatterDetail = MatterRow & {
  description: string;
  advice: string;
  summary: string;
  status_reason: string;
  members: { id: number; name: string }[];
  parties: { id: string; contact_id: string; name: string; role: string; note: string }[];
  notes: { id: string; at: string; author: string | null; text: string; internal: boolean; automatic: boolean }[];
  hearings: HearingRow[];
  deadlines: DeadlineRow[];
  costs: {
    id: string;
    kind: string;
    amount: string;
    spent_on: string;
    supplier: string | null;
    reference: string;
    label: string;
    paid: boolean;
  }[];
};

export type DeadlineRule = {
  id: number;
  code: string;
  label: string;
  labels: Record<string, string>;
  kind: string;
  duration: number;
  unit: "days" | "working_days" | "months";
  trigger: string;
  legal_basis: string;
  extend_to_working_day: boolean;
  is_active: boolean;
};

export type LegalRefs = {
  types: {
    id: number;
    code: string;
    label: string;
    labels: Record<string, string>;
    prefix: string;
    kind: MatterKind;
    review_days: number | null;
    is_active: boolean;
  }[];
  jurisdictions: { id: number; code: string; label: string; labels: Record<string, string>; is_active: boolean }[];
  rules: DeadlineRule[];
  rights: Record<"request" | "handle" | "view" | "manage" | "report" | "admin" | "handle_unit", boolean>;
};

export type Agenda = {
  hearings: {
    id: string;
    matter_id: string;
    number: string;
    title: string;
    starts_at: string;
    kind: HearingRow["kind"];
    room: string;
    jurisdiction: string | null;
  }[];
  deadlines: {
    id: string;
    matter_id: string;
    number: string;
    title: string;
    matter_title: string;
    kind: DeadlineRow["kind"];
    due_on: string;
    owner: string | null;
    overdue: boolean;
  }[];
};

export type Exposure = {
  count: number;
  claimed: string;
  provision: string;
  contingent: string;
  by_risk: { risk: Risk; count: number; claimed: string; provision: string }[];
};

const qs = (p: Record<string, string | number | undefined>) =>
  new URLSearchParams(
    Object.entries(p).filter(([, v]) => v !== undefined && v !== "") as [string, string][],
  ).toString();

export const matters = (p: Record<string, string | number | undefined>) =>
  request<List<MatterRow>>("GET", `/legal/matters?${qs(p)}`);
export const matter = (id: string) => request<MatterDetail>("GET", `/legal/matters/${encodeURIComponent(id)}`);
export const legalRefs = (entity: number) => request<LegalRefs>("GET", `/legal/references?entity=${entity}`);
export const agenda = (entity: number, days?: number) =>
  request<Agenda>("GET", `/legal/agenda?${qs({ entity, days })}`);
export const exposure = (entity: number) => request<Exposure>("GET", `/legal/reports/exposure?entity=${entity}`);
export const legalAgendaReport = (entity: number) =>
  request<{ overdue: number; next_30_days: number; hearings_30_days: number }>(
    "GET",
    `/legal/reports/agenda?entity=${entity}`,
  );
export const contactOptions = (entity: number) =>
  request<{ data: { id: string; name: string }[] }>("GET", `/contacts?entity=${entity}&limit=200`)
    .then((r) => r.data.map((c) => ({ value: c.id, label: c.name })))
    .catch(() => [] as { value: string; label: string }[]);

export const STATUS_TONE: Record<MatterStatus, "neutral" | "brand" | "info" | "warning" | "success"> = {
  requested: "info",
  open: "brand",
  suspended: "warning",
  closed: "success",
  cancelled: "neutral",
};
export const RISK_TONE: Record<Risk, "neutral" | "warning" | "danger"> = {
  remote: "neutral",
  possible: "warning",
  probable: "danger",
};
