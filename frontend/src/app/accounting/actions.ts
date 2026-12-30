"use server";

import { refresh } from "next/cache";
import { redirect } from "next/navigation";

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

/** Chart, journals and fiscal year of the country pack (idempotent). */
export async function installAccounting(_prev: FormState, form: FormData): Promise<FormState> {
  return run(() => request("POST", "/accounting/install", formObject(form, ["entity_id"])));
}

/** F03.1 / F04.1 — new entry from the line grid (empty lines ignored); `post` validates at once. */
export async function createEntry(_prev: FormState, form: FormData): Promise<FormState> {
  const lines = [];
  for (let i = 0; i < 20; i++) {
    const account = String(form.get(`account_${i}`) ?? "").trim();
    if (!account) continue;
    lines.push({
      account,
      debit: String(form.get(`debit_${i}`) ?? "") || "0",
      credit: String(form.get(`credit_${i}`) ?? "") || "0",
      partner_name: String(form.get(`partner_${i}`) ?? ""),
      label: String(form.get(`label_${i}`) ?? ""),
    });
  }
  const body = {
    ...formObject(form, ["entity_id", "journal", "date", "label", "reference", "currency", "rate"]),
    lines,
  };
  let created: { id: string };
  try {
    created = await request<{ id: string }>("POST", "/accounting/entries", {
      ...body,
      post: form.get("post") === "on",
    });
  } catch (err) {
    return toFormState(err);
  }
  redirect(`/accounting/entries/${created.id}`);
}

/** F04.1 post, F04.2 reverse. */
export async function entryAction(_prev: FormState, form: FormData): Promise<FormState> {
  const action = form.get("action") === "reverse" ? "reverse" : "post";
  return run(() => request("POST", `/accounting/entries/${id(form)}/${action}`, formObject(form, ["date"])));
}

export async function deleteDraft(_prev: FormState, form: FormData): Promise<FormState> {
  try {
    await request("DELETE", `/accounting/entries/${id(form)}`);
  } catch (err) {
    return toFormState(err);
  }
  redirect("/accounting");
}

export async function createAccount(_prev: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    request(
      "POST",
      "/accounting/accounts",
      formObject(form, ["entity_id", "code", "name", "kind", "nature", "parent_code"]),
    ),
  );
}

export async function toggleAccount(_prev: FormState, form: FormData): Promise<FormState> {
  return run(() => request("PATCH", `/accounting/accounts/${id(form)}`, { is_active: form.get("active") === "true" }));
}

/** F06.1 close / reopen a period, F06.2 close the fiscal year. */
export async function periodAction(_prev: FormState, form: FormData): Promise<FormState> {
  const action = form.get("action") === "reopen" ? "reopen" : "close";
  return run(() => request("POST", `/accounting/periods/${id(form)}/${action}`));
}

export async function closeFiscalYear(_prev: FormState, form: FormData): Promise<FormState> {
  return run(() => request("POST", `/accounting/fiscal-years/${id(form)}/close`));
}

export async function openFiscalYear(_prev: FormState, form: FormData): Promise<FormState> {
  return run(() => request("POST", "/accounting/fiscal-years", formObject(form, ["entity_id", "start", "months"])));
}

/** F01 — a journal added by hand (country without a pack, or an extra bank journal). */
export async function saveJournal(_prev: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    request("POST", "/accounting/journals", formObject(form, ["entity_id", "code", "name", "kind", "default_account"])),
  );
}

export async function setRate(_prev: FormState, form: FormData): Promise<FormState> {
  return run(() => request("POST", "/accounting/rates", formObject(form, ["entity_id", "currency", "date", "rate"])));
}

export async function revalue(_prev: FormState, form: FormData): Promise<FormState> {
  return run(() => request("POST", "/accounting/revalue", formObject(form, ["entity_id", "date"])));
}
