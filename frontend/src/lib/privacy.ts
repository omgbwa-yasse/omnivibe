import "server-only";

import { request } from "./api";

/** Module 125 Protection des données personnelles — rows of modules/privacy/api/serializers.py. */
export type List<T> = { data: T[]; total: number };
export type ProcessingStatus = "draft" | "active" | "retired";
export type RequestStatus = "received" | "in_progress" | "answered" | "rejected" | "closed";
export type RequestKind =
  "access" | "rectification" | "erasure" | "restriction" | "portability" | "objection" | "withdrawal";
export type Risk = "unassessed" | "none" | "risk" | "high";
export type BreachStatus = "open" | "assessed" | "closed";
export type Level = "low" | "medium" | "high";

export const KINDS: RequestKind[] = [
  "access",
  "rectification",
  "erasure",
  "restriction",
  "portability",
  "objection",
  "withdrawal",
];
export const RISKS: Exclude<Risk, "unassessed">[] = ["none", "risk", "high"];
export const NATURES = ["confidentiality", "integrity", "availability"] as const;
export const LEVELS: Level[] = ["low", "medium", "high"];

export type Category = { id: number; code: string; label: string; sensitive: boolean; is_active?: boolean };
export type PrivacyRefs = {
  categories: (Category & { labels: Record<string, string>; is_active: boolean })[];
  legal_bases: string[];
  authority: string;
  extension_days: number;
  rights: Record<"declare" | "view" | "handle" | "manage" | "report" | "admin", boolean>;
};
export type Note = { id: string; at: string; author: string | null; text: string; automatic: boolean };
export type Ref = { id: string; number: string; name: string };

export type ProcessingRow = {
  entity_id: number;
  id: string;
  number: string;
  name: string;
  legal_basis: string;
  status: ProcessingStatus;
  unit_name: string | null;
  owner_name: string | null;
  next_review_on: string | null;
  review_overdue: boolean;
  sensitive: boolean;
  transfer: boolean;
};
export type Dpia = {
  id: string;
  version: number;
  status: "draft" | "submitted" | "validated";
  necessity: string;
  risks: string;
  measures: string;
  residual_risk: Level | "";
  prior_consultation: boolean;
  author: string | null;
  reviewed_by: string | null;
  reviewed_at: string | null;
  review_note: string;
};
export type ProcessingDetail = ProcessingRow & {
  purpose: string;
  legitimate_interest: string;
  subjects: string;
  recipients: string;
  processors: string;
  transfer_countries: string;
  transfer_safeguard: string;
  retention: string;
  security_measures: string;
  unit_id: number | null;
  owner_id: number | null;
  dpia_required: boolean;
  activated_on: string | null;
  retired_reason: string;
  categories: Category[];
  dpia: Dpia | null;
  validated_dpia: boolean;
  allowed_actions: string[];
};

export type RequestRow = {
  entity_id: number;
  id: string;
  number: string;
  kind: RequestKind;
  requester_name: string;
  status: RequestStatus;
  received_on: string;
  due_on: string;
  handler: string | null;
  answered_on: string | null;
  overdue: boolean;
  purged: boolean;
};
export type RequestDetail = RequestRow & {
  requester_contact: string;
  channel: string;
  description: string;
  extended_on: string | null;
  extension_reason: string;
  identity_verified_at: string | null;
  identity_verified_by: string | null;
  identity_method: string;
  handler_id: number | null;
  response: string;
  rejection_reason: string;
  closed_on: string | null;
  identity_required: boolean;
  processings: Ref[];
  notes: Note[];
  allowed_actions: string[];
};
export type Found = { module: string; kind: string; id: string; label: string; link: string };

export type BreachRow = {
  entity_id: number;
  id: string;
  number: string;
  title: string;
  status: BreachStatus;
  risk: Risk;
  discovered_at: string;
  notify_deadline: string;
  authority_notified_at: string | null;
  deadline_passed: boolean;
  hours_left: number;
};
export type BreachDetail = BreachRow & {
  description: string;
  declared_by: string | null;
  nature: string[];
  subjects_count: number | null;
  consequences: string;
  measures: string;
  authority_reference: string;
  late_reason: string;
  subjects_notified_at: string | null;
  subjects_exemption: string;
  closed_at: string | null;
  categories: Category[];
  processings: Ref[];
  notes: Note[];
  allowed_actions: string[];
};

export type RegistryReport = {
  active: number;
  draft: number;
  sensitive: number;
  transfers: number;
  review_overdue: number;
  dpia_missing: number;
  by_basis: Record<string, number>;
};
export type RequestsReport = {
  received: number;
  open: number;
  overdue: number;
  answered: number;
  on_time_rate: number;
  average_days: number;
  by_kind: Record<string, number>;
};
export type BreachesReport = {
  total: number;
  open: number;
  notifiable: number;
  notified: number;
  on_time_rate: number;
  by_risk: Record<string, number>;
};

export const STATUS_TONE = {
  draft: "neutral",
  active: "success",
  retired: "neutral",
  received: "info",
  in_progress: "warning",
  answered: "success",
  rejected: "danger",
  closed: "neutral",
  open: "warning",
  assessed: "info",
} as const;
export const RISK_TONE = { unassessed: "warning", none: "success", risk: "warning", high: "danger" } as const;

export const privacyRefs = (entity: number) => request<PrivacyRefs>("GET", `/privacy/references?entity=${entity}`);
export const processings = (entity: number, status?: string) =>
  request<List<ProcessingRow>>("GET", `/privacy/processings?entity=${entity}${status ? `&status=${status}` : ""}`);
export const processing = (id: string) => request<ProcessingDetail>("GET", `/privacy/processings/${id}`);
export const subjectRequests = (entity: number, state: string, scope?: string) =>
  request<List<RequestRow>>(
    "GET",
    `/privacy/requests?entity=${entity}&state=${state}${scope ? `&scope=${scope}` : ""}`,
  );
export const subjectRequest = (id: string) => request<RequestDetail>("GET", `/privacy/requests/${id}`);
export const findData = (id: string, q: { email?: string; phone?: string; name?: string }) =>
  request<Found[]>("GET", `/privacy/requests/${id}/find?${new URLSearchParams(q as Record<string, string>)}`);
export const breaches = (entity: number, state: string) =>
  request<List<BreachRow>>("GET", `/privacy/breaches?entity=${entity}&state=${state}`);
export const breach = (id: string) => request<BreachDetail>("GET", `/privacy/breaches/${id}`);
export const privacyReport = <T>(code: "registry" | "requests" | "breaches", entity: number, start = "", end = "") =>
  request<T>("GET", `/privacy/reports/${code}?entity=${entity}&start=${start}&end=${end}`);
