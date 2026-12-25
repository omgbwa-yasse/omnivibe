"use server";

import { revalidatePath } from "next/cache";

import { request } from "@/lib/api";

export type ActionResult = { error?: string; ok?: boolean };

function message(err: unknown): string {
  const e = err as { message?: string; body?: { message?: string; errors?: Record<string, string[]> } };
  const errors = e?.body?.errors;
  if (errors) return Object.values(errors).flat().join(" ");
  return e?.body?.message ?? e?.message ?? "Erreur";
}

/** F03 / F04 / F09 — answer, write an internal note, resolve or reopen a conversation. */
export async function act(_prev: ActionResult, form: FormData): Promise<ActionResult> {
  const id = Number(form.get("id"));
  const op = String(form.get("op") ?? "");
  if (!id || !["reply", "note", "resolve", "reopen", "assign", "mark-read"].includes(op)) return { error: "Action inconnue" };
  const body: Record<string, unknown> = {};
  for (const k of ["text", "canned", "satisfaction"]) {
    const v = String(form.get(k) ?? "").trim();
    if (v) body[k] = v;
  }
  try {
    await request("POST", `/communication/conversations/${id}/${op}`, body);
  } catch (err) {
    return { error: message(err) };
  }
  revalidatePath("/communication/inbox");
  return { ok: true };
}

/** Add-on communication_meta — an approved WhatsApp template, outside the 24-hour window. */
export async function sendTemplate(_prev: ActionResult, form: FormData): Promise<ActionResult> {
  const id = Number(form.get("id"));
  const params = form.getAll("param").map((p) => String(p).trim());
  try {
    await request("POST", `/communication_meta/conversations/${id}/template`, {
      template: String(form.get("template") ?? ""),
      params,
    });
  } catch (err) {
    return { error: message(err) };
  }
  revalidatePath("/communication/inbox");
  return { ok: true };
}
