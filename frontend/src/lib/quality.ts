import "server-only";

import { request } from "./api";

/** Module 38 Qualité — rows of modules/quality/api/serializers.py. */
export type List<T> = { data: T[]; total: number };
export type NcStatus = "declared" | "analysis" | "in_treatment" | "to_verify" | "closed" | "cancelled";
export type ActionStatus = "planned" | "in_progress" | "done" | "verified" | "cancelled";
export type Severity = "minor" | "major" | "critical";

export type NcRow = {
  id: string;
  entity_id: number;
  number: string;
  title: string;
  source: "internal" | "customer" | "supplier" | "audit" | "other";
  category_id: number | null;
  category_label: string | null;
  process_id: string | null;
  process_label: string | null;
  severity: Severity;
  status: NcStatus;
  detected_on: string;
  reporter_name: string | null;
  owner_id: number | null;
  owner_name: string | null;
  customer: string;
  allowed_actions: ("start_analysis" | "analyse" | "add_action" | "close_minor" | "cancel")[];
};

export type ActionRow = {
  id: string;
  entity_id: number;
  number: string;
  kind: "corrective" | "preventive" | "improvement";
  nonconformity_id: string | null;
  nonconformity_number: string | null;
  title: string;
  description: string;
  owner_name: string | null;
  due_on: string;
  status: ActionStatus;
  result: string;
  verified_by_name: string | null;
  effective: boolean | null;
  verification_comment: string;
  cancel_reason: string;
  overdue: boolean;
  allowed_actions: ("start" | "complete" | "verify" | "cancel")[];
};

export type NcDetail = NcRow & {
  description: string;
  source_ref: string;
  customer_response: string;
  correction: string;
  disposition: string;
  analysis_method: string;
  causes_5m: string[];
  root_cause: string;
  cost: string | null;
  cancel_reason: string;
  actions: ActionRow[];
};

export type Objective = {
  id: string;
  title: string;
  unit_label: string;
  direction: "up" | "down";
  target: string;
  frequency: "monthly" | "quarterly" | "yearly";
  last_value: string | null;
  last_period: string | null;
  achieved: boolean | null;
  measurements: { id: string; period_end: string; value: string; comment: string }[];
};

export type ProcessRow = {
  id: string;
  entity_id: number;
  code: string;
  name: string;
  kind: "management" | "realisation" | "support";
  owner_id: number | null;
  owner_name: string | null;
  unit_name: string | null;
  purpose: string;
  objectives: Objective[];
  open_ncs: number;
};

export type ReviewRow = {
  id: string;
  entity_id: number;
  title: string;
  held_on: string;
  period_start: string;
  period_end: string;
  participants: string;
  status: "draft" | "held";
  conclusions: string;
  decisions: { id: string; text: string; action_number: string | null; action_status: ActionStatus | null }[];
};

export type ReviewDetail = ReviewRow & {
  can_review: boolean;
  inputs: {
    nonconformities: {
      open: number;
      created: number;
      closed: number;
      avg_closure_days: number | null;
      cost: string;
      created_by_source: Record<string, number>;
    };
    actions: { open: number; overdue: number; to_verify: number; verified: number; effectiveness: number | null };
    complaints: { received: number; open: number; closed: number; avg_days: number | null };
    objectives: {
      objective: string;
      process: string;
      target: string;
      value: string | null;
      achieved: boolean | null;
      unit: string;
    }[];
  };
};

export type QualityRefs = {
  categories: { id: number; label: string; default_severity: Severity; is_active: boolean }[];
  processes: { id: string; code: string; label: string }[];
};

const qs = (p: Record<string, string | number | undefined>) =>
  new URLSearchParams(
    Object.entries(p).filter(([, v]) => v !== undefined && v !== "") as [string, string][],
  ).toString();

export const ncs = (p: Record<string, string | number | undefined>) =>
  request<List<NcRow>>("GET", `/quality/nonconformities?${qs(p)}`);
export const nc = (id: string) => request<NcDetail>("GET", `/quality/nonconformities/${encodeURIComponent(id)}`);
export const qualityActions = (p: Record<string, string | number | undefined>) =>
  request<List<ActionRow>>("GET", `/quality/actions?${qs(p)}`);
export const processes = (entity: number) =>
  request<List<ProcessRow>>("GET", `/quality/processes?entity=${entity}&limit=100`);
export const reviews = (entity: number) =>
  request<List<ReviewRow>>("GET", `/quality/reviews?entity=${entity}&limit=50`);
export const review = (id: string) => request<ReviewDetail>("GET", `/quality/reviews/${encodeURIComponent(id)}`);
export const qualityRefs = (entity: number) => request<QualityRefs>("GET", `/quality/references?entity=${entity}`);
export const ncReport = (entity: number) =>
  request<{ open: number; open_by_severity: Record<string, number>; created: number; avg_closure_days: number | null }>(
    "GET",
    `/quality/reports/nonconformities?entity=${entity}`,
  );
export const actionReport = (entity: number) =>
  request<{ overdue: number; to_verify: number; effectiveness: number | null }>(
    "GET",
    `/quality/reports/actions?entity=${entity}`,
  );

export const NC_TONE: Record<NcStatus, "neutral" | "brand" | "info" | "warning" | "success"> = {
  declared: "info",
  analysis: "brand",
  in_treatment: "brand",
  to_verify: "warning",
  closed: "success",
  cancelled: "neutral",
};
export const ACTION_TONE: Record<ActionStatus, "neutral" | "brand" | "info" | "warning" | "success"> = {
  planned: "info",
  in_progress: "brand",
  done: "warning",
  verified: "success",
  cancelled: "neutral",
};
