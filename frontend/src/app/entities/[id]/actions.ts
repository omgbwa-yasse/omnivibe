"use server";

import { refresh } from "next/cache";

import type { FormState } from "@/components/form";
import { getT } from "@/i18n/server";
import { toFormState } from "@/lib/actions";
import { request } from "@/lib/api";

/** Module 3 — modules switched on for the entity (installation administrators). */
export async function saveModules(_prev: FormState, form: FormData): Promise<FormState> {
  const id = String(form.get("entity_id") ?? "");
  const all = form.get("mode") === "all";
  try {
    await request("PATCH", `/entities/${encodeURIComponent(id)}`, {
      enabled_modules: all ? [] : form.getAll("modules").map(String),
    });
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: (await getT()).t("entities.modulesSaved") };
}
