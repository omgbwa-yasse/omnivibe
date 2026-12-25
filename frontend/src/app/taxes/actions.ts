"use server";

import { refresh } from "next/cache";

import type { FormState } from "@/components/form";
import { getT } from "@/i18n/server";
import { formObject, toFormState } from "@/lib/actions";
import { request } from "@/lib/api";

async function run(call: () => Promise<unknown>): Promise<FormState> {
  try {
    await call();
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: (await getT()).t("finance.saved") };
}

/** Taxes, groups and substitutions of the country pack (idempotent). */
export async function installTaxes(_prev: FormState, form: FormData): Promise<FormState> {
  return run(() => request("POST", "/tax/install", formObject(form, ["entity_id"])));
}

/** F01.1 — new tax with its first rate. */
export async function createTax(_prev: FormState, form: FormData): Promise<FormState> {
  const body = formObject(form, [
    "entity_id",
    "code",
    "name",
    "kind",
    "scope",
    "value",
    "valid_from",
    "account_sale",
    "account_purchase",
    "report_tag",
  ]);
  return run(() =>
    request("POST", "/tax/taxes", {
      ...body,
      cascade: form.get("cascade") === "on",
      withholding: form.get("withholding") === "on",
    }),
  );
}

/** F01.3 — new dated rate (finance law); the previous one ends the day before. */
export async function addRate(_prev: FormState, form: FormData): Promise<FormState> {
  const id = encodeURIComponent(String(form.get("id")));
  return run(() => request("POST", `/tax/taxes/${id}/rates`, formObject(form, ["value", "valid_from"])));
}

export async function toggleTax(_prev: FormState, form: FormData): Promise<FormState> {
  const id = encodeURIComponent(String(form.get("id")));
  const action = form.get("action") === "restore" ? "restore" : "archive";
  return run(() => request("POST", `/tax/taxes/${id}/${action}`));
}
