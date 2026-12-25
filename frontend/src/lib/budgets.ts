import "server-only";

import { request } from "./api";

/** Module 29 — budgets: types and reads. */

export type Totals = { credit: string; committed: string; actual: string; available: string };
export type Budget = {
  id: string;
  name: string;
  year: number;
  start: string;
  end: string;
  kind: "initial" | "amending";
  status: "draft" | "submitted" | "voted" | "superseded" | "rejected" | "closed";
  currency: string;
  amends: string;
  voted_on: string | null;
  vote_reference: string;
  decision_note: string;
  expense: Totals;
  income: Totals;
};
export type BudgetLine = Totals & {
  id: string;
  code: string;
  label: string;
  kind: "expense" | "income";
  account_prefix: string;
  section_code: string;
  note: string;
  voted: string;
  rate: string;
};
export type Commitment = {
  id: string;
  date: string;
  line: string;
  line_id: string;
  amount: string;
  label: string;
  reference: string;
  supplier: string;
  state: "open" | "consumed" | "released";
  over_budget: boolean;
  closed_reason: string;
  source: string;
};
export type Transfer = {
  id: string;
  source: string;
  target: string;
  amount: string;
  reason: string;
  state: "pending" | "done" | "rejected";
  requested_by: number;
  created_at: string;
  decision_note: string;
};
export type BudgetDetail = Budget & {
  lines: BudgetLine[];
  commitments: Commitment[];
  transfers: Transfer[];
  can: string[];
  amending: string[];
};

export const budgetsOf = (entity: number) =>
  request<{ data: Budget[]; can: string[] }>("GET", `/budgets?entity=${entity}`);
export const budgetDetail = (id: string) => request<BudgetDetail>("GET", `/budgets/${encodeURIComponent(id)}`);
