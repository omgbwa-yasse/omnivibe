"use server";

import { refresh } from "next/cache";
import { redirect } from "next/navigation";

import type { FormState } from "@/components/form";
import { getT } from "@/i18n/server";
import { formObject, toFormState } from "@/lib/actions";
import { request } from "@/lib/api";

/** Module 28 — server actions; Django checks rights and rules (RG01–RG10). */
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

export async function createPayment(_p: FormState, form: FormData): Promise<FormState> {
  let id = "";
  try {
    const body = formObject(form, [
      "entity_id",
      "direction",
      "method_id",
      "amount",
      "date",
      "party_id",
      "label",
      "reference",
      "currency",
    ]);
    for (const k of ["party_id", "reference", "label", "currency"]) if (body[k] === "") delete body[k];
    id = String((await request<{ id: number }>("POST", "/payments/payments", body)).id);
    const source = String(form.get("source") ?? "").trim();
    const ref = String(form.get("source_ref") ?? "").trim();
    if (source && ref) {
      await request("POST", `/payments/payments/${id}/allocate`, {
        source,
        source_ref: ref,
        amount: form.get("amount"),
        label: form.get("doc_label"),
      });
    }
  } catch (err) {
    return toFormState(err);
  }
  redirect(`/payments/${id}`);
}

const ACTIONS = ["confirm", "fail", "cancel", "void", "refund", "allocate", "unallocate"];

export async function paymentAction(_p: FormState, form: FormData): Promise<FormState> {
  const action = String(form.get("action"));
  if (!ACTIONS.includes(action)) return { error: "?" };
  return run(() =>
    request(
      "POST",
      `/payments/payments/${enc(form)}/${action}`,
      formObject(form, ["reference", "reason", "amount", "source", "source_ref", "label", "allocation_id"]),
    ),
  );
}

export async function createBatch(_p: FormState, form: FormData): Promise<FormState> {
  let id = "";
  try {
    id = String(
      (await request<{ id: number }>("POST", "/payments/batches", formObject(form, ["entity_id", "label", "date"]))).id,
    );
  } catch (err) {
    return toFormState(err);
  }
  redirect(`/payments/batches/${id}`);
}

const BATCH_ACTIONS = ["confirm", "cancel", "add", "remove"];

export async function batchAction(_p: FormState, form: FormData): Promise<FormState> {
  const action = String(form.get("action"));
  if (!BATCH_ACTIONS.includes(action)) return { error: "?" };
  const body = {
    ...formObject(form, ["reason", "payment_id"]),
    payment_ids: form.getAll("payment_ids").map((v) => Number(v)),
  };
  return run(() => request("POST", `/payments/batches/${enc(form)}/${action}`, body));
}
