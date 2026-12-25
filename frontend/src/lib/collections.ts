import "server-only";

import { request } from "./api";

/** Module 126 — debt collection: types and reads. */

export type Bucket = "not_due" | "d1_30" | "d31_60" | "d61_90" | "d90_plus";
export const BUCKETS: Bucket[] = ["not_due", "d1_30", "d31_60", "d61_90", "d90_plus"];
export type CaseStatus = "active" | "promised" | "disputed" | "legal" | "closed";
export type AgedRow = Record<Bucket, string> & {
  partner_ref: string;
  partner_name: string;
  balance: string;
  case_id: string;
  case_status: CaseStatus | "";
};
export type Receivables = {
  date: string;
  rows: AgedRow[];
  totals: Record<Bucket, string>;
  receivable: string;
  dso: string | null;
  to_send: number;
  can: string[];
};
export type Channel = "email" | "sms" | "letter" | "call";
export type Case = {
  id: string;
  partner_ref: string;
  partner_name: string;
  status: CaseStatus;
  level: number;
  balance: string;
  overdue: string;
  oldest_due: string | null;
  late_days: number;
  suggest_legal: boolean;
  scenario: string;
  assigned_to: string;
  email: string;
  contact_email: string;
  legal_reason: string;
  note: string;
};
export type Reminder = {
  id: string;
  case_id: string;
  partner_name: string;
  level: number;
  channel: Channel;
  date: string;
  amount: string;
  subject: string;
  body: string;
  state: "to_send" | "sent" | "cancelled";
  sent_at: string | null;
  sent_to: string;
  error: string;
};
export type CaseDetail = Case & {
  items: { entry_number: string; date: string; due: string; label: string; open: string; late_days: number }[];
  reminders: Reminder[];
  promises: {
    id: string;
    amount: string;
    due_on: string;
    state: "open" | "kept" | "broken" | "cancelled";
    plan_ref: string;
    note: string;
  }[];
  disputes: { id: string; amount: string; reason: string; state: "open" | "resolved"; resolution: string }[];
  can: string[];
};
export type Step = {
  id: string;
  level: number;
  days_after_due: number;
  channel: Channel;
  subject: string;
  body: string;
  escalate: boolean;
};
export type Scenario = { id: string; name: string; is_default: boolean; is_active: boolean; steps: Step[] };

export const receivablesOf = (entity: number) =>
  request<Receivables>("GET", `/collections/receivables?entity=${entity}`);
export const casesOf = (entity: number, status = "open") =>
  request<{ data: Case[]; can: string[] }>(
    "GET",
    `/collections/cases?entity=${entity}&status=${encodeURIComponent(status)}`,
  );
export const caseDetail = (id: string) => request<CaseDetail>("GET", `/collections/cases/${encodeURIComponent(id)}`);
export const remindersOf = (entity: number, state = "to_send") =>
  request<{ data: Reminder[]; can: string[] }>("GET", `/collections/reminders?entity=${entity}&state=${state}`);
export const scenariosOf = (entity: number) =>
  request<{ data: Scenario[]; can: string[] }>("GET", `/collections/scenarios?entity=${entity}`);
