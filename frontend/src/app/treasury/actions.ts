"use server";

import { refresh } from "next/cache";

import type { FormState } from "@/components/form";
import { getT } from "@/i18n/server";
import { formObject, toFormState } from "@/lib/actions";
import { request } from "@/lib/api";

async function run(call: () => Promise<unknown>, okKey = "finance.saved"): Promise<FormState> {
  try {
    await call();
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: (await getT()).t(okKey) };
}

const id = (form: FormData, key = "id") => encodeURIComponent(String(form.get(key)));

export async function createCashAccount(_prev: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    request(
      "POST",
      "/treasury/accounts",
      formObject(form, [
        "entity_id",
        "code",
        "name",
        "kind",
        "currency",
        "institution",
        "account_number",
        "opening_balance",
        "opening_date",
        "ledger_account",
        "overdraft_limit",
      ]),
    ),
  );
}

/** F02.1 — the sign follows the direction chosen (in / out). */
export async function recordMovement(_prev: FormState, form: FormData): Promise<FormState> {
  const body = formObject(form, ["entity_id", "account_id", "date", "label", "category", "counterparty", "reference"]);
  const raw = String(form.get("amount") ?? "")
    .trim()
    .replace(/^-/, "");
  const amount = form.get("direction") === "out" ? `-${raw}` : raw;
  return run(() => request("POST", "/treasury/movements", { ...body, amount }));
}

export async function cancelMovement(_prev: FormState, form: FormData): Promise<FormState> {
  return run(() => request("POST", `/treasury/movements/${id(form)}/cancel`, formObject(form, ["reason"])));
}

export async function requestTransfer(_prev: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    request(
      "POST",
      "/treasury/transfers",
      formObject(form, ["entity_id", "source_id", "target_id", "amount", "date", "label", "rate"]),
    ),
  );
}

export async function decideTransfer(_prev: FormState, form: FormData): Promise<FormState> {
  const action = form.get("action") === "reject" ? "reject" : "approve";
  return run(() => request("POST", `/treasury/transfers/${id(form)}/${action}`, formObject(form, ["reason"])));
}

/** F04.1 — statement file (OFX or CSV), read on the server and sent as text. */
export async function importStatement(_prev: FormState, form: FormData): Promise<FormState> {
  const file = form.get("file");
  if (!(file instanceof File) || file.size === 0) return { error: (await getT()).t("treasury.chooseFile") };
  if (file.size > 5 * 1024 * 1024) return { error: (await getT()).t("treasury.fileTooBig") };
  const content = await file.text();
  const format = file.name.toLowerCase().endsWith(".ofx") || file.name.toLowerCase().endsWith(".qfx") ? "ofx" : "csv";
  try {
    const report = await request<{ new: number; duplicates: number; matched: number; created: number }>(
      "POST",
      `/treasury/accounts/${id(form, "account_id")}/statements`,
      { content, format, dry_run: form.get("dry_run") === "on" },
    );
    refresh();
    return { ok: (await getT()).t("treasury.imported", report) };
  } catch (err) {
    return toFormState(err);
  }
}

export async function reconcileLine(_prev: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    request("POST", `/treasury/lines/${id(form)}/reconcile`, formObject(form, ["category", "movement_id"])),
  );
}

export async function autoReconcile(_prev: FormState, form: FormData): Promise<FormState> {
  return run(() => request("POST", `/treasury/accounts/${id(form)}/auto-reconcile`));
}

/** F06 — cash count by denomination (q_<value> fields) or total. */
export async function countCash(_prev: FormState, form: FormData): Promise<FormState> {
  const lines = [...form.entries()]
    .filter(([k, v]) => k.startsWith("q_") && String(v).trim() !== "")
    .map(([k, v]) => ({ denomination: k.slice(2), quantity: Number(v) || 0 }));
  const body = { ...formObject(form, ["counted", "reason", "date"]), lines };
  return run(() => request("POST", `/treasury/accounts/${id(form)}/count`, body));
}

export async function closeCashAccount(_prev: FormState, form: FormData): Promise<FormState> {
  return run(() => request("POST", `/treasury/accounts/${id(form)}/close`));
}
