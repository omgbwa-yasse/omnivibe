"use server";

import { refresh } from "next/cache";
import { redirect } from "next/navigation";

import type { FormState } from "@/components/form";
import { toFormState } from "@/lib/actions";
import { request, upload } from "@/lib/api";

const str = (f: FormData, k: string) => String(f.get(k) ?? "").trim();

/** Inputs named m_<code> → {code: value} (checkboxes: "on" → true). */
function metadataOf(form: FormData): Record<string, unknown> {
  const out: Record<string, unknown> = {};
  for (const [k, v] of form.entries()) {
    if (!k.startsWith("m_") || v instanceof File) continue;
    out[k.slice(2)] = v === "on" ? true : v;
  }
  for (const k of form.getAll("bool_fields")) if (!(String(k) in out)) out[String(k)] = false;
  return out;
}

async function run(fn: () => Promise<unknown>, ok: string): Promise<FormState> {
  try {
    await fn();
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok };
}

/** Domain of values and its values (one per line, « CODE | libellé » or just the label). */
export async function saveDomain(_prev: FormState, form: FormData): Promise<FormState> {
  const id = str(form, "id");
  const values = str(form, "values")
    .split("\n")
    .map((l) => l.trim())
    .filter(Boolean)
    .map((l) => {
      const [a, b] = l.split("|").map((x) => x.trim());
      return b ? { code: a, label: b } : { label: a };
    });
  const body = {
    entity: Number(form.get("entity_id")),
    name: str(form, "name"),
    description: str(form, "description"),
    values,
  };
  return run(
    () => request(id ? "PATCH" : "POST", id ? `/archives/metadata/domains/${id}` : "/archives/metadata/domains", body),
    "Domaine enregistré",
  );
}

export async function saveField(_prev: FormState, form: FormData): Promise<FormState> {
  const id = str(form, "id");
  const body = {
    entity: Number(form.get("entity_id")),
    name: str(form, "name"),
    description: str(form, "description"),
    data_type: str(form, "data_type") || "text",
    domain_id: Number(form.get("domain_id") || 0) || null,
    max_length: Number(form.get("max_length") || 0) || null,
    searchable: form.get("searchable") === "on",
    is_active: form.get("is_active") !== null ? form.get("is_active") === "on" : true,
  };
  return run(
    () => request(id ? "PATCH" : "POST", id ? `/archives/metadata/fields/${id}` : "/archives/metadata/fields", body),
    "Métadonnée enregistrée",
  );
}

/** A type and its profile: field_ids checked, with required_<id>, readonly_<id>, group_<id>, default_<id>. */
export async function saveType(_prev: FormState, form: FormData): Promise<FormState> {
  const id = str(form, "id");
  const profile = form.getAll("field_ids").map((raw) => {
    const f = String(raw);
    return {
      field_id: Number(f),
      mandatory: form.get(`required_${f}`) === "on",
      readonly: form.get(`readonly_${f}`) === "on",
      group: str(form, `group_${f}`),
      default_value: str(form, `default_${f}`),
    };
  });
  const body: Record<string, unknown> = {
    entity: Number(form.get("entity_id")),
    name: str(form, "name"),
    description: str(form, "description"),
    code_prefix: str(form, "code_prefix"),
    default_node_id: Number(form.get("default_node_id") || 0) || null,
    is_active: form.get("is_active") !== null ? form.get("is_active") === "on" : true,
    profile,
  };
  if (!id) body.kind = str(form, "kind");
  if (form.has("doc_types_shown")) body.document_type_ids = form.getAll("document_type_ids").map(Number);
  return run(
    () => request(id ? "PATCH" : "POST", id ? `/archives/metadata/types/${id}` : "/archives/metadata/types", body),
    "Type enregistré",
  );
}

export async function createFolder(_prev: FormState, form: FormData): Promise<FormState> {
  let id: string;
  try {
    id = (
      await request<{ id: string }>("POST", "/archives/folders", {
        entity: Number(form.get("entity_id")),
        title: str(form, "title"),
        type_id: Number(form.get("type_id") || 0) || null,
        node_id: Number(form.get("node_id") || 0) || null,
        parent_id: str(form, "parent_id") || null,
        producer_id: Number(form.get("producer_id") || 0) || null,
        metadata: metadataOf(form),
      })
    ).id;
  } catch (err) {
    return toFormState(err);
  }
  redirect(`/archives/folders/${id}`);
}

export async function updateFolder(_prev: FormState, form: FormData): Promise<FormState> {
  const body: Record<string, unknown> = { metadata: metadataOf(form) };
  if (form.has("title")) body.title = str(form, "title");
  if (form.has("node_id")) body.node_id = Number(form.get("node_id") || 0) || null;
  if (form.has("status")) body.status = str(form, "status");
  return run(() => request("PATCH", `/archives/folders/${str(form, "id")}`, body), "Dossier enregistré");
}

/** File a digital document straight into a folder, with its type and metadata. */
export async function fileInFolder(_prev: FormState, form: FormData): Promise<FormState> {
  const body = new FormData();
  body.append("entity_id", String(form.get("entity_id")));
  body.append("folder_id", str(form, "folder_id"));
  body.append("title", str(form, "title"));
  const type = str(form, "type_id");
  if (type) body.append("type_id", type);
  body.append("metadata", JSON.stringify(metadataOf(form)));
  const file = form.get("file");
  if (file instanceof File && file.size > 0) body.append("file", file, file.name);
  return run(() => upload("/archives/documents", body), "Document ajouté au dossier");
}

/** Type, metadata and folder of an existing document. */
export async function describeDocument(_prev: FormState, form: FormData): Promise<FormState> {
  const body: Record<string, unknown> = { metadata: metadataOf(form) };
  if (form.has("type_id")) body.type_id = Number(form.get("type_id") || 0) || null;
  if (form.has("folder_id")) {
    const f = str(form, "folder_id");
    if (f) body.folder_id = f;
    else body.detach = true;
  }
  return run(() => request("POST", `/archives/documents/${str(form, "id")}/describe`, body), "Description enregistrée");
}
