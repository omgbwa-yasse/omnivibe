"use server";

import { refresh } from "next/cache";
import { redirect } from "next/navigation";

import type { FormState } from "@/components/form";
import { getT } from "@/i18n/server";
import { formObject, toFormState } from "@/lib/actions";
import { request } from "@/lib/api";

/** A05 — entity header and mandatory mentions. */
export async function saveLetterhead(_prev: FormState, form: FormData): Promise<FormState> {
  const entity = String(form.get("entity_id") ?? "");
  try {
    await request("PUT", `/documents/letterhead?entity=${entity}`, formObject(form, ["title", "lines", "footer"]));
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: (await getT()).t("documents.saved") };
}

/** A06 — the entity's own version of a template. */
export async function saveTemplate(_prev: FormState, form: FormData): Promise<FormState> {
  const entity = String(form.get("entity_id") ?? "");
  const code = String(form.get("code") ?? "");
  try {
    await request("PUT", `/documents/templates/${encodeURIComponent(code)}?entity=${entity}`, {
      subject: String(form.get("subject") ?? ""),
      body: String(form.get("body") ?? ""),
    });
  } catch (err) {
    return toFormState(err);
  }
  redirect("/documents");
}

/** A07 — back to the delivered text. */
export async function resetTemplate(form: FormData) {
  const entity = String(form.get("entity_id") ?? "");
  const code = String(form.get("code") ?? "");
  await request("DELETE", `/documents/templates/${encodeURIComponent(code)}?entity=${entity}`);
  redirect("/documents");
}
