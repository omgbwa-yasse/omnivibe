"use server";

import { revalidatePath } from "next/cache";

import { request } from "@/lib/api";

export type MetaResult = { error?: string; ok?: string };

function message(err: unknown): string {
  const e = err as { message?: string; body?: { message?: string; errors?: Record<string, string[]> } };
  const errors = e?.body?.errors;
  if (errors) return Object.values(errors).flat().join(" ");
  return e?.body?.message ?? e?.message ?? "Erreur";
}

const FIELDS = ["kind", "name", "provider", "phone_number_id", "waba_id", "display_phone", "page_id", "instagram_id",
  "access_token", "app_secret"] as const;

/** Create (no id) or change an account. Empty secrets keep the stored ones. */
export async function saveAccount(_prev: MetaResult, form: FormData): Promise<MetaResult> {
  const id = String(form.get("id") ?? "");
  const body: Record<string, unknown> = { entity: Number(form.get("entity")) };
  for (const k of FIELDS) {
    const v = form.get(k);
    if (v !== null) body[k] = String(v).trim();
  }
  try {
    await request(id ? "PATCH" : "POST", id ? `/communication_meta/accounts/${id}` : "/communication_meta/accounts", body);
  } catch (err) {
    return { error: message(err) };
  }
  revalidatePath("/communication/meta");
  return { ok: id ? "Compte enregistré." : "Compte connecté." };
}

/** Test the connection, copy the templates, or (demo account) simulate a customer message. */
export async function accountOp(_prev: MetaResult, form: FormData): Promise<MetaResult> {
  const id = Number(form.get("id"));
  const op = String(form.get("op") ?? "");
  if (!id || !["test", "sync", "simulate", "statuses"].includes(op)) return { error: "Action inconnue" };
  const body =
    op === "simulate"
      ? { text: String(form.get("text") ?? ""), from: String(form.get("from") ?? ""), name: String(form.get("name") ?? ""), platform: String(form.get("platform") ?? "") }
      : op === "statuses"
        ? { statuses: true }
        : {};
  try {
    const out = await request<{ test_ok?: boolean; test_error?: string; synced?: number; messages?: number; statuses?: number }>(
      "POST",
      `/communication_meta/accounts/${id}/${op === "statuses" ? "simulate" : op}`,
      body,
    );
    revalidatePath("/communication/meta");
    if (op === "test") return out.test_ok ? { ok: "Connexion réussie." } : { error: out.test_error || "Échec" };
    if (op === "sync") return { ok: `${out.synced ?? 0} modèle(s) copié(s).` };
    if (op === "statuses") return { ok: `${out.statuses ?? 0} accusé(s) simulé(s).` };
    return { ok: "Message reçu dans la boîte de réception." };
  } catch (err) {
    return { error: message(err) };
  }
}
