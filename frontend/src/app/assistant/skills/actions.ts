"use server";

import { refresh } from "next/cache";

import type { FormState } from "@/components/form";
import { toFormState } from "@/lib/actions";
import { request, upload } from "@/lib/api";

/** Write a skill, or change one (owner, or a person the owner allowed). */
export async function saveSkill(_prev: FormState, form: FormData): Promise<FormState> {
  const id = String(form.get("id") ?? "");
  const data: Record<string, unknown> = {
    name: String(form.get("name") ?? ""),
    description: String(form.get("description") ?? ""),
    content: String(form.get("content") ?? ""),
  };
  if (form.has("scope")) data.scope = String(form.get("scope"));
  if (form.has("is_active_shown")) data.is_active = form.get("is_active") === "on";
  try {
    if (id) await request("PATCH", `/ai/skills/${encodeURIComponent(id)}`, data);
    else await request("POST", "/ai/skills", { ...data, entity: Number(form.get("entity_id")) });
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: "Skill enregistré" };
}

/** Import a SKILL.md (or any .md file): name and description come from its front matter. */
export async function importSkill(_prev: FormState, form: FormData): Promise<FormState> {
  const file = form.get("file");
  if (!(file instanceof File) || !file.size) return { error: "Choisissez un fichier .md" };
  const body = new FormData();
  body.set("entity", String(form.get("entity_id")));
  body.set("scope", String(form.get("scope") ?? "personal"));
  body.set("file", file);
  try {
    await upload("/ai/skills", body);
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: "Skill importé" };
}

/** The owner of a shared skill chooses who else may change it. */
export async function saveEditors(_prev: FormState, form: FormData): Promise<FormState> {
  try {
    await request("PUT", `/ai/skills/${encodeURIComponent(String(form.get("id")))}/editors`, {
      user_ids: form.getAll("user_ids").map(Number),
    });
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: "Droits enregistrés" };
}

export async function shareSkill(form: FormData) {
  await request("PATCH", `/ai/skills/${encodeURIComponent(String(form.get("id")))}`, {
    scope: String(form.get("scope")),
  });
  refresh();
}

export async function deleteSkill(form: FormData) {
  await request("DELETE", `/ai/skills/${encodeURIComponent(String(form.get("id")))}`);
  refresh();
}
