import "server-only";

import { request } from "./api";

/** Module 28 — payments: types and reads (generic resources of omni.vertical). */

export type Method = {
  id: number;
  code: string;
  name: string;
  kind: "cash" | "mobile_money" | "card" | "bank_transfer" | "cheque" | "other";
  account_id: string | null;
  fee_rate: string;
  fee_fixed: string;
  requires_reference: boolean;
  min_amount: string;
  max_amount: string | null;
  is_active: boolean;
};
export type PaymentStatus = "pending" | "confirmed" | "failed" | "cancelled" | "refunded" | "voided";
export type Payment = {
  id: number;
  number: string;
  receipt_number: string;
  direction: "in" | "out";
  date: string;
  method_id: number;
  amount: string;
  currency: string;
  fee: string;
  party_id: number | null;
  reference: string;
  source: string;
  source_ref: string;
  label: string;
  status: PaymentStatus;
  status_reason: string;
  refunded_amount: string;
  refundable: string;
  allocated: string;
  batch_id: number | null;
  allowed_actions?: string[];
};
export type Allocation = {
  id: number;
  payment_id: number;
  source: string;
  source_ref: string;
  label: string;
  amount: string;
};
export type Batch = {
  id: number;
  number: string;
  label: string;
  date: string;
  status: "draft" | "confirmed" | "cancelled";
  status_reason: string;
  count: number;
  total: string;
  allowed_actions?: string[];
};
type List<T> = { data: T[]; total: number };

const q = (params: Record<string, string | number | undefined | null>) =>
  new URLSearchParams(
    Object.entries(params).filter(([, v]) => v !== undefined && v !== null && v !== "") as [string, string][],
  ).toString();

export const methodsOf = (entity: number) =>
  request<List<Method>>("GET", `/payments/methods?${q({ entity_id: entity, limit: 100 })}`);
export const paymentsOf = (entity: number, f: { status?: string; direction?: string; batch_id?: string } = {}) =>
  request<List<Payment>>("GET", `/payments/payments?${q({ entity_id: entity, limit: 200, ...f })}`);
export const paymentDetail = (id: string) => request<Payment>("GET", `/payments/payments/${encodeURIComponent(id)}`);
export const allocationsOf = (entity: number, payment: string) =>
  request<List<Allocation>>("GET", `/payments/allocations?${q({ entity_id: entity, payment_id: payment })}`);
export const batchesOf = (entity: number) =>
  request<List<Batch>>("GET", `/payments/batches?${q({ entity_id: entity, limit: 100 })}`);
export const batchDetail = (id: string) => request<Batch>("GET", `/payments/batches/${encodeURIComponent(id)}`);
export const contactsOf = (entity: number) =>
  request<{ data: { id: number; name: string }[] }>("GET", `/contacts?entity=${entity}&limit=200`);
