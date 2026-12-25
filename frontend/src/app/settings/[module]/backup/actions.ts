"use server";

import { refresh } from "next/cache";

import type { FormState } from "@/components/form";
import { formObject, toFormState } from "@/lib/actions";
import { request } from "@/lib/api";

/** Module 141 — make a backup of the app for the current entity (fields: module, entity). */
export async function createBackup(_prev: FormState, form: FormData): Promise<FormState> {
  const mod = String(form.get("module"));
  if (!/^[a-z0-9_]+$/.test(mod)) return { error: "Application inconnue." };
  try {
    await request("POST", `/backups/${mod}`, formObject(form, ["entity"]));
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: "Sauvegarde lancée." };
}

/** Module 141 — run the import that was just simulated (field: job). */
export async function confirmImport(_prev: FormState, form: FormData): Promise<FormState> {
  const job = Number(form.get("job"));
  try {
    await request("POST", `/backups/jobs/${job}/confirm`);
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: "Import lancé." };
}
