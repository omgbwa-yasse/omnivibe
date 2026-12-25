"use server";

import { refresh } from "next/cache";

import type { FormState } from "@/components/form";
import { getT } from "@/i18n/server";
import { formObject, toFormState } from "@/lib/actions";
import { request } from "@/lib/api";

/** Module 126 — server actions; Django checks rights and rules (RG01–RG08). */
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

export async function runDunning(_p: FormState, form: FormData): Promise<FormState> {
  let stats = { opened: 0, reminders: 0, closed: 0 };
  try {
    stats = await request("POST", "/collections/run", formObject(form, ["entity_id"]));
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: (await getT()).t("collections.runDone", stats) };
}

const CASE_ACTIONS = ["promise", "plan", "dispute", "legal", "close", "assign", "email"];

export async function caseAction(_p: FormState, form: FormData): Promise<FormState> {
  const action = String(form.get("action"));
  if (!CASE_ACTIONS.includes(action)) return { error: "?" };
  return run(() =>
    request(
      "POST",
      `/collections/cases/${enc(form)}/${action}`,
      formObject(form, ["amount", "due_on", "note", "installments", "first_due", "reason", "username", "email"]),
    ),
  );
}

export async function cancelPromise(_p: FormState, form: FormData): Promise<FormState> {
  return run(() => request("POST", `/collections/promises/${enc(form)}/cancel`, {}));
}

export async function resolveDispute(_p: FormState, form: FormData): Promise<FormState> {
  return run(() => request("POST", `/collections/disputes/${enc(form)}/resolve`, formObject(form, ["resolution"])));
}

export async function reminderAction(_p: FormState, form: FormData): Promise<FormState> {
  const action = form.get("action") === "cancel" ? "cancel" : "send";
  return run(() => request("POST", `/collections/reminders/${enc(form)}/${action}`, {}));
}

export async function sendAll(_p: FormState, form: FormData): Promise<FormState> {
  let res: { sent: number; failed: { partner_name: string; error: string }[] };
  try {
    res = await request("POST", "/collections/reminders/send-all", formObject(form, ["entity_id", "channel"]));
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  const { t } = await getT();
  if (res.failed.length === 0) return { ok: t("collections.sentDone", { count: res.sent }) };
  return {
    error: t("collections.sentPartial", {
      sent: res.sent,
      failed: res.failed.length,
      names: res.failed.map((f) => f.partner_name).join(", "),
    }),
  };
}

export async function saveStep(_p: FormState, form: FormData): Promise<FormState> {
  const body = {
    ...formObject(form, ["level", "days_after_due", "channel", "subject", "body"]),
    escalate: form.get("escalate") === "on",
  };
  return run(() =>
    form.get("id")
      ? request("PATCH", `/collections/steps/${enc(form)}`, body)
      : request("POST", `/collections/scenarios/${enc(form, "scenario_id")}/steps`, body),
  );
}

export async function deleteStep(_p: FormState, form: FormData): Promise<FormState> {
  return run(() => request("DELETE", `/collections/steps/${enc(form)}`));
}
