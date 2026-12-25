import "server-only";

import { request } from "./api";

/** Module 119 — analytic accounting: types and reads. */

export type Axis = {
  id: number;
  code: string;
  label: string;
  mandatory: boolean;
  is_active: boolean;
  sections: number;
};
export type Section = {
  id: string;
  axis_id: number;
  code: string;
  name: string;
  parent_id: string;
  unit_id: number | null;
  is_active: boolean;
};
export type RuleShare = { section_id: string; section: string; name: string; percent: string };
export type Rule = {
  id: string;
  axis_id: number;
  name: string;
  account_prefix: string;
  journal_code: string;
  priority: number;
  is_active: boolean;
  starts_on: string | null;
  ends_on: string | null;
  shares: RuleShare[];
};
export type ReportRow = {
  id: string;
  code: string;
  name: string;
  parent_id: string;
  depth: number;
  is_active: boolean;
  expense: string;
  income: string;
  result: string;
  other: string;
};
export type Report = {
  axis: Axis;
  start: string | null;
  end: string | null;
  rows: ReportRow[];
  to_allocate: number;
  can: string[];
};
export type AnalyticLine = {
  id: number;
  date: string;
  axis: string;
  section: string;
  section_name: string;
  amount: string;
  account: string;
  kind: string;
  label: string;
  entry_id: string;
  entry_number: string;
  journal_line_id: number;
  percent: string;
  source: string;
};
export type OpenLine = {
  id: number;
  date: string;
  entry_number: string;
  account: string;
  kind: string;
  label: string;
  amount: string;
};

const q = (params: Record<string, string | number | undefined | null>) => {
  const s = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) if (v !== undefined && v !== null && v !== "") s.set(k, String(v));
  return s.toString();
};

export const axesOf = (entity: number, all = false) =>
  request<{ data: Axis[]; can: string[] }>("GET", `/analytic/axes?${q({ entity, state: all ? "all" : "" })}`);
export const sectionsOf = (entity: number, axis?: string, all = false) =>
  request<{ data: Section[] }>("GET", `/analytic/sections?${q({ entity, axis, state: all ? "all" : "" })}`);
export const rulesOf = (entity: number, axis?: string) =>
  request<{ data: Rule[] }>("GET", `/analytic/rules?${q({ entity, axis })}`);
export const analyticReport = (entity: number, axis?: string, start?: string, end?: string) =>
  request<Report>("GET", `/analytic/report?${q({ entity, axis, start, end })}`);
export const analyticLines = (
  entity: number,
  axis?: string,
  start?: string,
  end?: string,
  offset = 0,
  section?: string,
) =>
  request<{ data: AnalyticLine[]; total: number; limit: number; offset: number }>(
    "GET",
    `/analytic/lines?${q({ entity, axis, start, end, offset, section, limit: 100 })}`,
  );
export const openLines = (entity: number, axis?: string, start?: string, end?: string) =>
  request<{ axis: Axis; data: OpenLine[] }>("GET", `/analytic/unallocated?${q({ entity, axis, start, end })}`);
