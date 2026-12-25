"use server";

import { refresh } from "next/cache";

import type { FormState } from "@/components/form";
import { getT } from "@/i18n/server";
import { formObject, toFormState } from "@/lib/actions";
import { request } from "@/lib/api";

/** Module 119 — server actions; Django checks rights and rules (RG01–RG06). */
async function run(call: () => Promise<unknown>, okKey = "finance.saved"): Promise<FormState> {
  try {
    await call();
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: (await getT()).t(okKey) };
}

const enc = (form: FormData, key = "id") => encodeURIComponent(String(form.get(key) ?? ""));

/** One percentage field per section, named `share_<section id>`; empty fields are ignored. */
function shares(form: FormData) {
  const out: { section_id: string; percent: string }[] = [];
  for (const [k, v] of form.entries()) {
    const value = String(v).trim().replace(",", ".");
    if (k.startsWith("share_") && value && Number(value) !== 0) out.push({ section_id: k.slice(6), percent: value });
  }
  return out;
}

export async function saveAxis(_p: FormState, form: FormData): Promise<FormState> {
  const body = { ...formObject(form, ["entity_id", "code", "label"]), mandatory: form.get("mandatory") === "on" };
  return run(() =>
    form.get("id") ? request("PATCH", `/analytic/axes/${enc(form)}`, body) : request("POST", "/analytic/axes", body),
  );
}

export async function setActive(_p: FormState, form: FormData): Promise<FormState> {
  const kind = String(form.get("kind"));
  if (!["axes", "sections", "rules"].includes(kind)) return { error: "?" };
  return run(() => request("PATCH", `/analytic/${kind}/${enc(form)}`, { is_active: form.get("active") === "true" }));
}

export async function saveSection(_p: FormState, form: FormData): Promise<FormState> {
  const body = formObject(form, ["entity_id", "axis", "code", "name", "parent_id"]);
  return run(() =>
    form.get("id")
      ? request("PATCH", `/analytic/sections/${enc(form)}`, body)
      : request("POST", "/analytic/sections", body),
  );
}

export async function saveRule(_p: FormState, form: FormData): Promise<FormState> {
  const body = {
    ...formObject(form, [
      "entity_id",
      "axis",
      "name",
      "account_prefix",
      "journal_code",
      "priority",
      "starts_on",
      "ends_on",
    ]),
    shares: shares(form),
  };
  return run(() =>
    form.get("id") ? request("PATCH", `/analytic/rules/${enc(form)}`, body) : request("POST", "/analytic/rules", body),
  );
}

export async function allocate(_p: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    request("POST", `/analytic/journal-lines/${enc(form, "line_id")}/allocate`, {
      ...formObject(form, ["entity_id", "axis"]),
      shares: shares(form),
    }),
  );
}

export async function rebuild(_p: FormState, form: FormData): Promise<FormState> {
  return run(() => request("POST", "/analytic/rebuild", formObject(form, ["entity_id", "start", "end"])));
}
