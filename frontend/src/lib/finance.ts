import "server-only";

import { request } from "./api";

/** Finance modules 25 (accounting), 26 (tax engine), 27 (treasury): types and reads. */

// ---- 25 Accounting ----------------------------------------------------------------------------------

export type Ledger = {
  id: string;
  code: string;
  name: string;
  framework: string;
  currency: string;
  is_primary: boolean;
};
export type JournalInfo = {
  id: string;
  code: string;
  name: string;
  kind: string;
  is_active: boolean;
  ledger: string;
  default_account: string;
};
export type PeriodInfo = { id: number; start: string; end: string; state: "open" | "closed" };
export type FiscalYearInfo = {
  id: string;
  name: string;
  start: string;
  end: string;
  state: "open" | "closed";
  ledger: string;
  periods: PeriodInfo[];
};
export type AccountingSetup = {
  ledgers: Ledger[];
  journals: JournalInfo[];
  fiscal_years: FiscalYearInfo[];
  can: string[];
};

export type AccountRow = {
  id: string;
  code: string;
  name: string;
  kind: string;
  nature: string;
  parent: string;
  reconcilable: boolean;
  is_active: boolean;
};

export type EntryLine = {
  id: number;
  account: string;
  account_name: string;
  label: string;
  debit: string;
  credit: string;
  amount_currency: string;
  partner_ref: string;
  partner_name: string;
  due_date: string | null;
  tax_code: string;
  matching: string;
};

export type EntryRow = {
  id: string;
  number: string;
  date: string;
  journal: string;
  label: string;
  reference: string;
  state: "draft" | "posted";
  kind: string;
  currency: string;
  rate: string;
  source: string;
  reversal_of: string | null;
  reversed: boolean;
  total: string;
  lines?: EntryLine[];
  can?: string[];
};

export type Page<T> = { data: T[]; total: number; limit: number; offset: number; can?: string[] };

export type TrialBalance = {
  currency: string;
  rows: { account: string; name: string; opening: string; debit: string; credit: string; closing: string }[];
  totals: { opening: string; debit: string; credit: string; closing: string };
  balanced: boolean;
};

export type Statement = {
  kind: string;
  currency?: string;
  lines: { code: string; label: string; side: string; amount: string }[];
  totals?: Record<string, string>;
  message?: string;
};

export type TaxReport = {
  currency: string;
  rows: { tax: string; account: string; side: string; base: string; amount: string }[];
  collected: string;
  deductible: string;
  due: string;
};

export const accountingSetup = (entity: number) =>
  request<AccountingSetup>("GET", `/accounting/setup?entity=${entity}`);
export const accountsOf = (entity: number, q = "") =>
  request<{ data: AccountRow[] }>(
    "GET",
    `/accounting/accounts?entity=${entity}${q ? `&q=${encodeURIComponent(q)}` : ""}`,
  );
export const entriesOf = (params: URLSearchParams) => request<Page<EntryRow>>("GET", `/accounting/entries?${params}`);
export const entry = (id: string) => request<EntryRow>("GET", `/accounting/entries/${encodeURIComponent(id)}`);
export const accountingReport = <T>(name: string, params: URLSearchParams) =>
  request<T>("GET", `/accounting/reports/${name}?${params}`);

// ---- 26 Tax engine ----------------------------------------------------------------------------------

export type TaxRow = {
  id: string;
  code: string;
  name: string;
  kind: string;
  scope: string;
  cascade: boolean;
  withholding: boolean;
  account_sale: string;
  account_purchase: string;
  report_tag: string;
  is_active: boolean;
  rate: string | null;
  rates: { value: string; valid_from: string; valid_until: string | null }[];
};
export type TaxGroupRow = { id: string; code: string; name: string; taxes: string[] };
export type TaxComputation = {
  currency: string;
  lines: {
    key: string;
    base: string;
    tax: string;
    total: string;
    taxes: { code: string; name: string; amount: string }[];
  }[];
  by_tax: { code: string; name: string; rate: string; base: string; amount: string; account: string }[];
  totals: { base: string; tax: string; total: string };
};

export const taxesOf = (entity: number, all = false) =>
  request<{ data: TaxRow[]; can: string[] }>("GET", `/tax/taxes?entity=${entity}${all ? "&state=all" : ""}`);
export const taxGroupsOf = (entity: number) => request<{ data: TaxGroupRow[] }>("GET", `/tax/groups?entity=${entity}`);
export const taxRegimesOf = (entity: number) =>
  request<{ data: { code: string; label: string; mappings: { source: string; target: string }[] }[] }>(
    "GET",
    `/tax/regimes?entity=${entity}`,
  );
export const computeTaxes = (entity: number, body: unknown) =>
  request<TaxComputation>("POST", `/tax/compute?entity=${entity}`, body);

// ---- 27 Treasury ------------------------------------------------------------------------------------

export type CashAccountRow = {
  id: string;
  code: string;
  name: string;
  kind: "bank" | "cash" | "mobile_money";
  currency: string;
  institution: string;
  account_number: string;
  ledger_account: string;
  is_active: boolean;
  balance: string;
  denominations: string[];
  unreconciled?: { id: number; date: string; amount: string; label: string; reference: string }[];
  can?: string[];
};
export type MovementRow = {
  id: string;
  date: string;
  account: string;
  amount: string;
  currency: string;
  label: string;
  category: string;
  counterparty: string;
  reference: string;
  state: "recorded" | "cancelled";
  reconciled: boolean;
  transfer: string | null;
  cancel_reason: string;
};
export type TransferRow = {
  id: string;
  date: string;
  source: string;
  target: string;
  amount: string;
  target_amount: string;
  label: string;
  state: "pending" | "done" | "rejected";
  reason: string;
};
export type Position = {
  date: string;
  accounts: {
    id: string;
    code: string;
    name: string;
    kind: string;
    currency: string;
    balance: string;
    unreconciled: number;
  }[];
  totals: Record<string, string>;
  forecast: { days: number; flow: string }[];
  can: string[];
};

export const treasuryPosition = (entity: number) => request<Position>("GET", `/treasury/position?entity=${entity}`);
export const cashAccountsOf = (entity: number) =>
  request<{ data: CashAccountRow[]; can: string[] }>("GET", `/treasury/accounts?entity=${entity}`);
export const cashAccount = (id: string) =>
  request<CashAccountRow>("GET", `/treasury/accounts/${encodeURIComponent(id)}`);
export const movementsOf = (params: URLSearchParams) =>
  request<Page<MovementRow>>("GET", `/treasury/movements?${params}`);
export const transfersOf = (entity: number, state = "") =>
  request<{ data: TransferRow[] }>("GET", `/treasury/transfers?entity=${entity}${state ? `&state=${state}` : ""}`);
export const categoriesOf = (entity: number) =>
  request<{ data: { code: string; label: string; account_code: string }[] }>(
    "GET",
    `/treasury/categories?entity=${entity}`,
  );
