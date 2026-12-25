"use server";

import { refresh } from "next/cache";
import { redirect } from "next/navigation";

import type { FormState } from "@/components/form";
import { getT } from "@/i18n/server";
import { formObject, toFormState } from "@/lib/actions";
import {
  documentAction,
  request,
  saveStorage,
  setLocalStorage,
  testStorage,
  upload,
  type DocumentRow,
  type FilingNodeRow,
} from "@/lib/api";

/** Rebuild a clean multipart body: only the expected fields go to Django. */
function multipart(form: FormData, fields: string[]): FormData {
  const out = new FormData();
  for (const f of fields) {
    const v = form.get(f);
    if (v === null) continue;
    if (v instanceof File) {
      if (v.size > 0) out.append(f, v, v.name);
    } else if (v !== "") {
      out.append(f, v);
    }
  }
  return out;
}

/** A03 — file a document (multipart). */
export async function fileDocument(_prev: FormState, form: FormData): Promise<FormState> {
  const body = multipart(form, ["entity_id", "node_id", "folder_id", "producer_id", "title", "document_date", "file"]);
  body.append("confidential", form.get("confidential") === "on" ? "true" : "false");
  let id: string;
  try {
    id = (await upload<DocumentRow>("/archives/documents", body)).id;
  } catch (err) {
    return toFormState(err);
  }
  redirect(`/archives/${id}`);
}

/** A04 — add a version. */
export async function addVersion(_prev: FormState, form: FormData): Promise<FormState> {
  const id = String(form.get("id") ?? "");
  try {
    await upload<DocumentRow>(`/archives/documents/${encodeURIComponent(id)}/versions`, multipart(form, ["file"]));
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: (await getT()).t("archives.actions.done") };
}

/** A05 — edit the record. */
export async function updateDocument(_prev: FormState, form: FormData): Promise<FormState> {
  const id = String(form.get("id") ?? "");
  const changes: Record<string, unknown> = {
    ...formObject(form, ["title", "node_id", "document_date"]),
    ...(form.has("producer_id") ? { producer_id: Number(form.get("producer_id") || 0) || null } : {}),
    confidential: form.get("confidential") === "on",
  };
  if (changes.document_date === "") changes.document_date = null;
  try {
    await request<DocumentRow>("PATCH", `/archives/documents/${encodeURIComponent(id)}`, changes);
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: (await getT()).t("archives.actions.done") };
}

/** A06 close, A09 destroy, A10 keep. */
export async function documentTransition(_prev: FormState, form: FormData): Promise<FormState> {
  const id = String(form.get("id") ?? "");
  const action = String(form.get("action") ?? "");
  const { t } = await getT();
  if (action !== "close" && action !== "destroy_files" && action !== "keep") return { error: t("errors.generic") };
  try {
    await documentAction(id, action, action === "destroy_files" ? { reason: String(form.get("reason") ?? "") } : {});
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: t("archives.actions.done") };
}

/** A01 — create or edit a heading of the filing plan. */
export async function saveNode(_prev: FormState, form: FormData): Promise<FormState> {
  const id = String(form.get("id") ?? "");
  const data: Record<string, unknown> = {
    ...formObject(form, ["code", "title", "parent_id", "retention_rule_id"]),
    is_active: form.get("is_active") === "on",
  };
  data.parent_id = data.parent_id ? Number(data.parent_id) : null;
  data.retention_rule_id = data.retention_rule_id ? Number(data.retention_rule_id) : null;
  try {
    if (id) {
      await request<FilingNodeRow>("PATCH", `/archives/plan/${encodeURIComponent(id)}`, data);
    } else {
      await request<FilingNodeRow>("POST", "/archives/plan", { ...data, entity_id: Number(form.get("entity_id")) });
    }
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: (await getT()).t("archives.actions.done") };
}

/** Retention schedule — create or edit a rule (period, final action, legal reference). */
export async function saveRule(_prev: FormState, form: FormData): Promise<FormState> {
  const id = String(form.get("id") ?? "");
  const data: Record<string, unknown> = {
    ...formObject(form, ["code", "title", "retention_years", "final_action", "legal_reference", "legal_text", "notes"]),
    is_active: form.get("is_active") === "on",
  };
  data.retention_years = data.retention_years === "" ? undefined : Number(data.retention_years);
  try {
    if (id) {
      await request("PATCH", `/archives/retention-rules/${encodeURIComponent(id)}`, data);
    } else {
      await request("POST", "/archives/retention-rules", { ...data, entity_id: Number(form.get("entity_id")) });
    }
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: (await getT()).t("archives.actions.done") };
}

/** Storage — save a provider's settings; the connection is tested before activation. */
export async function saveStorageSettings(_prev: FormState, form: FormData): Promise<FormState> {
  const options: Record<string, string> = {};
  const secrets: Record<string, string> = {};
  for (const [key, value] of form.entries()) {
    if (typeof value !== "string") continue;
    if (key.startsWith("opt_")) options[key.slice(4)] = value;
    else if (key.startsWith("sec_")) secrets[key.slice(4)] = value;
  }
  try {
    await saveStorage({
      entity_id: Number(form.get("entity_id")),
      provider: String(form.get("provider") ?? ""),
      options,
      secrets,
    });
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: (await getT()).t("archives.storage.saved") };
}

/** Storage — re-test the active provider. */
export async function testStorageConnection(_prev: FormState, form: FormData): Promise<FormState> {
  const { t } = await getT();
  try {
    const config = await testStorage(Number(form.get("entity_id")));
    refresh();
    if (config.last_check_ok) return { ok: t("archives.storage.testOk") };
    return { error: config.last_error || t("archives.storage.testFailed") };
  } catch (err) {
    return toFormState(err);
  }
}

/** Storage — new files go back to the local disk (older files stay where they are). */
export async function activateLocalStorage(_prev: FormState, form: FormData): Promise<FormState> {
  try {
    await setLocalStorage(Number(form.get("entity_id")));
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: (await getT()).t("archives.storage.localDone") };
}

/** Add-on "Digital documents" — attach a file to a mail, filed in the archives. */
export async function attachToMail(_prev: FormState, form: FormData): Promise<FormState> {
  const mailId = String(form.get("mail_id") ?? "");
  try {
    await upload<DocumentRow>(
      `/correspondence/mails/${encodeURIComponent(mailId)}/documents`,
      multipart(form, ["node_id", "title", "file"]),
    );
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: (await getT()).t("archives.actions.done") };
}
