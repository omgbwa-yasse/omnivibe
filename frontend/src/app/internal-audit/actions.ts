"use server";

import { refresh } from "next/cache";
import { redirect } from "next/navigation";

import type { FormState } from "@/components/form";
import { getT } from "@/i18n/server";
import { toFormState } from "@/lib/actions";
import { request, upload } from "@/lib/api";

/**
 * Module 118 — one server action for every form; Django checks rights, states and rules.
 * Hidden `$path` names the endpoint under /internal-audit, `$method` the verb (POST by default),
 * `$bools` the checkboxes to send as booleans, `$redirect` opens the created audit.
 * A field `labels.fr` becomes `{labels: {fr}}`; a repeated field (multiple select) becomes a list.
 */
export async function submitAudit(_prev: FormState, form: FormData): Promise<FormState> {
  const path = String(form.get("$path") ?? "");
  if (!/^[a-z0-9/_-]+$/i.test(path)) return { error: "Invalid path." };
  const m = form.get("$method");
  const method = m === "PATCH" || m === "DELETE" ? m : "POST";
  const bools = String(form.get("$bools") ?? "")
    .split(",")
    .filter(Boolean);
  const body: Record<string, unknown> = {};
  for (const key of new Set(form.keys())) {
    if (key.startsWith("$")) continue;
    const all = form.getAll(key).map((v) => (typeof v === "string" ? v.trim() : v));
    const value = all.length > 1 || key.endsWith("_ids") ? all.filter((v) => v !== "") : all[0];
    const [head, sub] = key.split(".");
    if (sub) body[head] = { ...((body[head] as Record<string, unknown>) ?? {}), [sub]: value };
    else body[key] = value;
  }
  for (const b of bools) body[b] = form.get(b) === "on" || form.get(b) === "true";
  let id: string | undefined;
  try {
    id = (await request<{ id?: string }>(method, `/internal-audit/${path}`, body)).id;
  } catch (err) {
    return toFormState(err);
  }
  if (form.get("$redirect") && id) redirect(`/internal-audit/${id}`);
  refresh();
  return { ok: (await getT()).t("internalAudit.done") };
}

/** Add-on audit_documents — supporting evidence of an engagement (multipart). */
export async function uploadAuditDocument(_prev: FormState, form: FormData): Promise<FormState> {
  const id = String(form.get("audit_id") ?? "");
  const file = form.get("file");
  const { t } = await getT();
  if (!(file instanceof File) || file.size === 0) return { fields: { file: [t("internalAudit.docs.choose")] } };
  const body = new FormData();
  body.set("file", file);
  body.set("title", String(form.get("title") ?? ""));
  try {
    await upload(`/internal-audit/audits/${encodeURIComponent(id)}/documents`, body);
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: t("internalAudit.done") };
}
