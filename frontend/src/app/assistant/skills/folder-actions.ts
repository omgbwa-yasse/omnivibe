"use server";

import { refresh } from "next/cache";

import type { FormState } from "@/components/form";
import { toFormState } from "@/lib/actions";
import { request } from "@/lib/api";

/** Add-on ai_skills — the heading of the filing plan where my generated files are filed (empty: none). */
export async function setFolder(_prev: FormState, form: FormData): Promise<FormState> {
  try {
    await request("PUT", `/ai_skills/folder?entity=${Number(form.get("entity_id"))}`, {
      node_id: Number(form.get("node_id") || 0) || null,
    });
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: "Dossier enregistré" };
}
