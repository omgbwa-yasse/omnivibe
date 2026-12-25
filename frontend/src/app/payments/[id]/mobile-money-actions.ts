"use server";

import { refresh } from "next/cache";

import type { FormState } from "@/components/form";
import { toFormState } from "@/lib/actions";
import { request } from "@/lib/api";

/** Add-on payments_mobile_money — make (or reuse) the payment link of a pending incoming payment. */
export async function createPayLink(_prev: FormState, form: FormData): Promise<FormState> {
  try {
    await request("POST", "/payments_mobile_money/links", { payment: Number(form.get("payment")) });
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: "Lien de paiement prêt." };
}
