"use server";

import { refresh } from "next/cache";
import { redirect } from "next/navigation";

import type { FormState } from "@/components/form";
import { getT } from "@/i18n/server";
import { formObject, toFormState } from "@/lib/actions";
import { Contact, contactAction, findRow, request, type ContactRow } from "@/lib/api";
import { ApiValidationError } from "@/lib/outlet";

const FIELDS = ["name", "company_id", "job_title", "email", "phone", "address", "city", "country", "notes"];

/** Only same-site relative paths are accepted as a return address. */
const safeBack = (v: FormDataEntryValue | null) => {
  const s = typeof v === "string" ? v : "";
  return s.startsWith("/") && !s.startsWith("//") ? s : null;
};

/** "État, Fournisseur" → ["État", "Fournisseur"] */
const tags = (form: FormData) =>
  String(form.get("tags") ?? "")
    .split(",")
    .map((t) => t.trim())
    .filter(Boolean);

function payload(form: FormData) {
  const data: Record<string, unknown> = { ...formObject(form, FIELDS), tags: tags(form) };
  if (data.company_id === "") data.company_id = null;
  return data;
}

/** A01 — create; on a possible duplicate (A02) the candidates come back to the form. */
export async function createContact(_prev: FormState, form: FormData): Promise<FormState> {
  const data = {
    ...payload(form),
    entity_id: String(form.get("entity_id") ?? ""),
    kind: String(form.get("kind") ?? ""),
    allow_duplicate: form.get("allow_duplicate") === "on",
  };
  let id: string;
  try {
    id = String((await Contact.create(data)).toJSON().id);
  } catch (err) {
    const dupIds =
      err instanceof ApiValidationError
        ? (err as unknown as { errors?: Record<string, string[]> }).errors?.duplicate_of
        : undefined;
    if (dupIds?.length) {
      const rows = (await Promise.all(dupIds.map((d) => findRow<ContactRow>(Contact, d)))).filter(
        (r): r is ContactRow => r !== null,
      );
      const { t } = await getT();
      return {
        error: t("contacts.duplicates.title"),
        candidates: rows.map((r) => ({
          id: r.id,
          name: r.name,
          detail: [r.company_name, r.email, r.phone, r.city].filter(Boolean).join(" · "),
        })),
      };
    }
    return toFormState(err);
  }
  redirect(safeBack(form.get("back")) ?? `/contacts/${id}`);
}

/** A03 — edit. */
export async function updateContact(_prev: FormState, form: FormData): Promise<FormState> {
  const id = String(form.get("id") ?? "");
  try {
    await request<ContactRow>("PATCH", `/contacts/${encodeURIComponent(id)}`, payload(form));
  } catch (err) {
    return toFormState(err);
  }
  redirect(`/contacts/${id}`);
}

/** A04, A05, A06 — the button's `action` value names the transition. */
export async function contactTransition(_prev: FormState, form: FormData): Promise<FormState> {
  const id = String(form.get("id") ?? "");
  const action = String(form.get("action") ?? "");
  const { t } = await getT();
  if (action !== "archive" && action !== "restore" && action !== "merge") return { error: t("errors.generic") };
  try {
    await contactAction(id, action, action === "merge" ? { absorbed_id: String(form.get("absorbed_id") ?? "") } : {});
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: t("contacts.actions.done") };
}
