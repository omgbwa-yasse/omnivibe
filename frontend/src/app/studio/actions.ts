"use server";

import { refresh } from "next/cache";
import { redirect } from "next/navigation";

import type { FormState } from "@/components/form";
import { getT } from "@/i18n/server";
import { formObject, toFormState } from "@/lib/actions";
import { request, type StudioModuleRow } from "@/lib/api";

const ok = async () => ({ ok: (await getT()).t("studio.saved") });

export async function createModule(_prev: FormState, form: FormData): Promise<FormState> {
  let code: string;
  try {
    code = (
      await request<StudioModuleRow>("POST", "/studio/modules", {
        ...formObject(form, ["code", "name", "description"]),
        entity: Number(form.get("entity_id")),
      })
    ).code;
  } catch (err) {
    return toFormState(err);
  }
  redirect(`/studio/${code}`);
}

export async function saveObject(_prev: FormState, form: FormData): Promise<FormState> {
  try {
    await request(
      "POST",
      `/studio/modules/${String(form.get("module"))}/objects?entity=${Number(form.get("entity_id"))}`,
      {
        ...formObject(form, ["code", "name", "name_plural", "extends", "title_field", "number_prefix"]),
        id: form.get("id") ? Number(form.get("id")) : undefined,
      },
    );
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return ok();
}

export async function saveField(_prev: FormState, form: FormData): Promise<FormState> {
  const mod = String(form.get("module"));
  const obj = String(form.get("object"));
  try {
    await request("POST", `/studio/modules/${mod}/objects/${obj}/fields?entity=${Number(form.get("entity_id"))}`, {
      ...formObject(form, ["code", "label", "type", "target", "formula", "choices"]),
      id: form.get("id") ? Number(form.get("id")) : undefined,
      required: form.get("required") === "on",
      searchable: form.get("searchable") === "on",
      is_personal: form.get("is_personal") === "on",
      archive: form.get("archive") === "1",
    });
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return ok();
}

export async function saveRule(_prev: FormState, form: FormData): Promise<FormState> {
  const mod = String(form.get("module"));
  const obj = String(form.get("object"));
  const kind = String(form.get("action_type") ?? "notify");
  const action: Record<string, unknown> = { type: kind };
  if (kind === "set_field") Object.assign(action, { field: form.get("field"), expression: form.get("expression") });
  else action.message = form.get("message");
  try {
    await request("POST", `/studio/modules/${mod}/objects/${obj}/rules?entity=${Number(form.get("entity_id"))}`, {
      ...formObject(form, ["name", "trigger", "condition"]),
      actions: [action],
    });
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return ok();
}

export async function packageModule(_prev: FormState, form: FormData): Promise<FormState> {
  try {
    await request(
      "POST",
      `/studio/modules/${String(form.get("module"))}/package?entity=${Number(form.get("entity_id"))}`,
      formObject(form, ["version", "license", "notes"]),
    );
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return ok();
}

export async function packageAction(_prev: FormState, form: FormData): Promise<FormState> {
  try {
    await request(
      "POST",
      `/studio/packages/${Number(form.get("package"))}/action`,
      formObject(form, ["action", "comment"]),
    );
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return ok();
}

export async function installPackage(_prev: FormState, form: FormData): Promise<FormState> {
  const file = form.get("file");
  const document = file instanceof File && file.size > 0 ? await file.text() : undefined;
  let code: string;
  try {
    code = (
      await request<StudioModuleRow>("POST", "/studio/install", {
        entity: Number(form.get("entity_id")),
        package: form.get("package") ? Number(form.get("package")) : undefined,
        document,
      })
    ).code;
  } catch (err) {
    return toFormState(err);
  }
  redirect(`/studio/${code}`);
}

export async function saveRecord(_prev: FormState, form: FormData): Promise<FormState> {
  const mod = String(form.get("module"));
  const obj = String(form.get("object"));
  const id = form.get("record") ? Number(form.get("record")) : null;
  const data: Record<string, unknown> = {};
  for (const [k, v] of form.entries()) {
    if (!k.startsWith("f:")) continue;
    const key = k.slice(2);
    if (form.getAll(k).length > 1) data[key] = form.getAll(k).map(String);
    else data[key] = String(v);
  }
  for (const k of String(form.get("booleans") ?? "")
    .split(",")
    .filter(Boolean))
    data[k] = form.get(`f:${k}`) === "on";
  try {
    if (id) await request("PATCH", `/studio/records/${id}`, { data });
    else
      await request("POST", `/studio/modules/${mod}/objects/${obj}/records?entity=${Number(form.get("entity_id"))}`, {
        data,
        parent_id: String(form.get("parent_id") ?? ""),
      });
  } catch (err) {
    return toFormState(err);
  }
  redirect(`/studio/apps/${mod}/${obj}`);
}
