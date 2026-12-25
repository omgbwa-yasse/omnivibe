import "server-only";

import type { Tone } from "./labels";
import { request } from "./api";

/** Module 32 Paie: types and reads (modules/payroll/api). */

type Params = Record<string, string | number | undefined>;
const qs = (p: Params) => {
  const q = new URLSearchParams();
  for (const [k, v] of Object.entries(p)) if (v !== undefined && v !== "") q.set(k, String(v));
  return q.toString();
};
const get = <T>(path: string, p: Params = {}) => request<T>("GET", `/payroll/${path}?${qs(p)}`);

export type PeriodStatus = "open" | "calculated" | "validated" | "closed";
export const PERIOD_TONE: Record<PeriodStatus, Tone> = {
  open: "neutral",
  calculated: "info",
  validated: "brand",
  closed: "success",
};

export type Period = {
  id: string;
  label: string;
  starts_on: string;
  ends_on: string;
  payment_date: string;
  status: PeriodStatus;
  calculated_at: string | null;
  validated_at: string | null;
  closed_at: string | null;
};
export type Payslip = {
  id: string;
  employee_id: string;
  employee_name: string;
  employee_number: string;
  period_id: string;
  period_label: string;
  period_status: PeriodStatus;
  kind: "normal" | "final";
  number: string;
  paid_days: string;
  gross: string;
  deductions: string;
  net: string;
  employer_charges: string;
  bases: Record<string, string>;
  content_hash: string;
  distributed_at: string | null;
};
export type Line = {
  code: string;
  label: string;
  kind: string;
  printable: boolean;
  base: string | null;
  quantity: string | null;
  rate: string | null;
  employer_rate: string | null;
  amount: string;
  employer_amount: string;
  trace: { version?: string; used?: Record<string, string[]>; recall?: string };
};
export type Anomaly = {
  id: string;
  employee: string;
  code: string;
  blocking: boolean;
  message: string;
  acknowledged: boolean;
  note: string;
};
export type Variable = {
  id: string;
  employee_id: string;
  employee_name: string;
  item_id: string;
  item_code: string;
  item_name: string;
  quantity: string | null;
  rate: string | null;
  amount: string | null;
  source: "manual" | "import" | "attendance" | "shifts" | "recall";
  note: string;
};
export type DeclarationRow = {
  id: string;
  code: string;
  name: string;
  due_on: string;
  totals: Record<string, string>;
  filed_at: string | null;
};
export type PeriodDetail = Period & {
  allowed_actions: string[];
  payslips: Payslip[];
  anomalies: Anomaly[];
  variables: Variable[];
  declarations: DeclarationRow[];
};
export type Recall = {
  id: string;
  employee_name: string;
  origin_label: string;
  target_label: string;
  reason: string;
  differences: Record<string, string>;
  created_at: string;
};
export type Item = {
  id: string;
  code: string;
  name: string;
  kind: string;
  order: number;
  printable: boolean;
  is_active: boolean;
  is_system: boolean;
  agency_code: string;
  version: {
    valid_from: string;
    base: string;
    rate: string;
    amount: string;
    employer_rate: string;
    employer_amount: string;
    bases: string[];
    source: string;
  } | null;
};
export type Config = {
  items: Item[];
  bases: { id: string; code: string; name: string; ceiling_constant: string }[];
  constants: {
    id: string;
    code: string;
    name: string;
    unit: string;
    is_system: boolean;
    value: string | null;
    valid_from: string | null;
    source: string;
    verify: boolean;
  }[];
  scales: {
    id: string;
    code: string;
    name: string;
    mode: string;
    valid_from: string | null;
    verify: boolean;
    source: string;
    brackets: { lower: string; upper: string | null; rate: string; amount: string }[];
  }[];
  profiles: { id: string; code: string; name: string; is_active: boolean; items: string[] }[];
  agencies: { id: string; code: string; name: string }[];
  registration: { social_number: string; tax_id: string; family_regime: string; risk_class: string };
  to_verify: {
    kind: "constant" | "scale";
    id: number;
    code: string;
    name: string;
    value: string;
    valid_from: string;
    source: string;
  }[];
  next_number: string;
  can_manage: boolean;
};

export const me = (entity: number) =>
  get<{ employee: { id: string; name: string; number: string } | null; payslips: Payslip[] }>("me", { entity });
export const periods = (entity: number) => get<Period[]>("periods", { entity });
export const periodDetail = (id: string) => get<PeriodDetail>(`periods/${encodeURIComponent(id)}`);
export const payslip = (id: string) =>
  get<Payslip & { lines: Line[]; anomalies: { code: string; blocking: boolean; message: string }[] }>(
    `payslips/${encodeURIComponent(id)}`,
  );
export const recalls = (entity: number) => get<Recall[]>("recalls", { entity });
export const report = (periodId: string, name: string) =>
  get<unknown>(`periods/${encodeURIComponent(periodId)}/reports/${name}`);
export const config = (entity: number) => get<Config>("config", { entity });

export const money = (v: string | number | null | undefined, intl = "fr-FR") =>
  v === null || v === undefined || v === ""
    ? ""
    : new Intl.NumberFormat(intl, { maximumFractionDigits: 0 }).format(Number(v));
