"use server";

import { refresh } from "next/cache";
import { redirect } from "next/navigation";

import type { FormState } from "@/components/form";
import { getT } from "@/i18n/server";
import { formObject, toFormState } from "@/lib/actions";
import { request } from "@/lib/api";

/** Module 29 — server actions; Django checks rights and rules (RG01–RG07, SoD1, SoD2). */
async function run(call: () => Promise<unknown>, okKey = "finance.saved"): Promise<FormState> {
  try {
    await call();
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: (await getT()).t(okKey) };
}

const enc = (form: FormData, key = "id") => encodeURIComponent(String(form.get(key) ?? ""));

export async function createBudget(_p: FormState, form: FormData): Promise<FormState> {
  let id = "";
  try {
    const b = await request<{ id: string }>(
      "POST",
      "/budgets",
      formObject(form, ["entity_id", "name", "year", "start", "end"]),
    );
    id = b.id;
  } catch (err) {
    return toFormState(err);
  }
  redirect(`/budgets/${id}`);
}

export async function saveLine(_p: FormState, form: FormData): Promise<FormState> {
  const body = formObject(form, [
    "budget_id",
    "code",
    "label",
    "kind",
    "account_prefix",
    "section_code",
    "amount",
    "note",
  ]);
  return run(() =>
    form.get("id") ? request("PATCH", `/budgets/lines/${enc(form)}`, body) : request("POST", "/budgets/lines", body),
  );
}

export async function deleteLine(_p: FormState, form: FormData): Promise<FormState> {
  return run(() => request("DELETE", `/budgets/lines/${enc(form)}`));
}

const BUDGET_ACTIONS = ["submit", "vote", "reject", "close"];

export async function budgetAction(_p: FormState, form: FormData): Promise<FormState> {
  const action = String(form.get("action"));
  if (!BUDGET_ACTIONS.includes(action)) return { error: "?" };
  return run(() =>
    request("POST", `/budgets/${enc(form)}/${action}`, formObject(form, ["voted_on", "reference", "note"])),
  );
}

export async function amend(_p: FormState, form: FormData): Promise<FormState> {
  let id = "";
  try {
    id = (await request<{ id: string }>("POST", `/budgets/${enc(form)}/amend`, formObject(form, ["name"]))).id;
  } catch (err) {
    return toFormState(err);
  }
  redirect(`/budgets/${id}`);
}

export async function commit(_p: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    request(
      "POST",
      "/budgets/commitments",
      formObject(form, ["entity_id", "line_id", "date", "amount", "label", "reference", "supplier"]),
    ),
  );
}

export async function commitmentAction(_p: FormState, form: FormData): Promise<FormState> {
  const action = form.get("action") === "consume" ? "consume" : "release";
  return run(() => request("POST", `/budgets/commitments/${enc(form)}/${action}`, formObject(form, ["reason"])));
}

export async function requestTransfer(_p: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    request("POST", "/budgets/transfers", formObject(form, ["source_id", "target_id", "amount", "reason"])),
  );
}

export async function decideTransfer(_p: FormState, form: FormData): Promise<FormState> {
  const action = form.get("action") === "approve" ? "approve" : "reject";
  return run(() => request("POST", `/budgets/transfers/${enc(form)}/${action}`, formObject(form, ["note"])));
}
