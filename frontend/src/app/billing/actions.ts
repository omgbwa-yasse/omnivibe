"use server";

import { refresh } from "next/cache";
import { redirect } from "next/navigation";

import type { FormState } from "@/components/form";
import { getT } from "@/i18n/server";
import { formObject, toFormState } from "@/lib/actions";
import { request, type BillingPayment } from "@/lib/api";

export type PayState = FormState & { payment?: BillingPayment };

export async function saveAccount(_prev: FormState, form: FormData): Promise<FormState> {
  try {
    await request(
      "POST",
      "/billing/account",
      formObject(form, ["legal_name", "country", "currency", "email", "tax_id", "address"]),
    );
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: (await getT()).t("billing.saved") };
}

export async function subscriptionAction(_prev: FormState, form: FormData): Promise<FormState> {
  try {
    await request("POST", "/billing/subscription", {
      action: String(form.get("action") ?? "subscribe"),
      plan: String(form.get("plan") ?? ""),
      period: String(form.get("period") ?? "month"),
      seats: Number(form.get("seats") ?? 1),
      coupon: String(form.get("coupon") ?? ""),
    });
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: (await getT()).t("billing.saved") };
}

/** A09 — redirect to the provider, or show the transfer instructions. */
export async function payInvoice(_prev: PayState, form: FormData): Promise<PayState> {
  let payment: BillingPayment;
  try {
    payment = await request<BillingPayment>("POST", `/billing/invoices/${String(form.get("invoice"))}/pay`, {
      gateway: Number(form.get("gateway")),
    });
  } catch (err) {
    return toFormState(err);
  }
  if (payment.checkout_url) redirect(payment.checkout_url);
  return { payment };
}

/* ---- operator ---- */

export async function saveGateway(_prev: FormState, form: FormData): Promise<FormState> {
  const secrets: Record<string, string> = {};
  for (const [k, v] of form.entries()) if (k.startsWith("secret:") && String(v)) secrets[k.slice(7)] = String(v);
  const list = (name: string) =>
    String(form.get(name) ?? "")
      .split(",")
      .map((s) => s.trim().toUpperCase())
      .filter(Boolean);
  try {
    await request("POST", "/billing/operator/gateways", {
      id: form.get("id") ? Number(form.get("id")) : undefined,
      gateway: String(form.get("gateway") ?? ""),
      name: String(form.get("name") ?? ""),
      secrets: Object.keys(secrets).length ? secrets : undefined,
      options: form.get("instructions") ? { instructions: String(form.get("instructions")) } : {},
      test_mode: form.get("test_mode") === "on",
      is_active: form.get("is_active") === "on",
      countries: list("countries"),
      currencies: list("currencies"),
    });
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: (await getT()).t("billing.saved") };
}

export async function operatorAction(_prev: FormState, form: FormData): Promise<FormState> {
  const { t } = await getT();
  try {
    const r = await request<Record<string, unknown>>("POST", "/billing/operator/actions", {
      action: String(form.get("action") ?? ""),
      invoice: form.get("invoice") ? String(form.get("invoice")) : undefined,
      reference: String(form.get("reference") ?? ""),
    });
    refresh();
    return { ok: t("billing.admin.done", { result: JSON.stringify(r) }) };
  } catch (err) {
    return toFormState(err);
  }
}
