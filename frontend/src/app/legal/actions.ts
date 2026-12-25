"use server";

import { refresh } from "next/cache";
import { redirect } from "next/navigation";

import type { FormState } from "@/components/form";
import { getT } from "@/i18n/server";
import { toFormState } from "@/lib/actions";
import { request } from "@/lib/api";

/** Module 117 — server actions; Django checks rights, states and rules. */
const str = (f: FormData, k: string) => String(f.get(k) ?? "").trim();
const opt = (f: FormData, k: string) => str(f, k) || null;
const base = (f: FormData) => `/legal/matters/${encodeURIComponent(str(f, "id"))}`;

async function run(fn: () => Promise<unknown>): Promise<FormState> {
  try {
    await fn();
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: (await getT()).t("legal.done") };
}

async function create(path: string, body: Record<string, unknown>): Promise<FormState> {
  let id: string;
  try {
    id = (await request<{ id: string }>("POST", path, body)).id;
  } catch (err) {
    return toFormState(err);
  }
  redirect(`/legal/${id}`);
}

/** B01 — open a matter. */
export async function openMatter(_prev: FormState, form: FormData): Promise<FormState> {
  return create("/legal/matters", {
    entity_id: str(form, "entity_id"),
    type_id: str(form, "type_id"),
    title: str(form, "title"),
    description: str(form, "description"),
    jurisdiction_id: opt(form, "jurisdiction_id"),
    court_reference: str(form, "court_reference"),
    our_role: str(form, "our_role") || "other",
    claimed_amount: opt(form, "claimed_amount"),
    risk: str(form, "risk") || "possible",
    provision_amount: opt(form, "provision_amount"),
    confidential: form.get("confidential") === "on",
  });
}

/** A01 — ask the legal team. */
export async function requestAdvice(_prev: FormState, form: FormData): Promise<FormState> {
  return create("/legal/matters/advice", {
    entity_id: str(form, "entity_id"),
    title: str(form, "title"),
    question: str(form, "question"),
    wanted_by: opt(form, "wanted_by"),
    confidential: form.get("confidential") === "on",
  });
}

/** F08 — risk, amounts, reference. */
export async function updateMatter(_prev: FormState, form: FormData): Promise<FormState> {
  const body: Record<string, unknown> = {};
  for (const k of ["title", "court_reference", "our_role", "claimed_amount", "risk", "provision_amount", "advice"]) {
    if (form.has(k)) body[k] = str(form, k);
  }
  if (form.has("jurisdiction_id")) body.jurisdiction_id = opt(form, "jurisdiction_id");
  return run(() => request("PATCH", base(form), body));
}

/** Transitions and sub-objects: `step` names the endpoint, the other fields are its body. */
export async function matterStep(_prev: FormState, form: FormData): Promise<FormState> {
  const step = str(form, "step");
  const body: Record<string, unknown> = {};
  for (const [k, v] of form.entries()) {
    if (["id", "step"].includes(k) || k.startsWith("$")) continue;
    body[k] = typeof v === "string" ? v.trim() : v;
  }
  if (step === "notes") body.internal = form.get("internal") === "on";
  if (step === "costs") body.paid = form.get("paid") === "on";
  for (const k of ["starts_at", "new_start"]) {
    if (typeof body[k] === "string" && body[k]) body[k] = `${body[k]}:00${str(form, "tz")}`;
  }
  delete body.tz;
  return run(() => request("POST", `${base(form)}/${step}`, body));
}

/** F01 / F06 — create or update a matter type, a jurisdiction or a deadline rule (by code). */
export async function saveReference(_prev: FormState, form: FormData): Promise<FormState> {
  const kind = str(form, "ref");
  const body: Record<string, unknown> = {
    entity_id: Number(str(form, "entity_id")),
    code: str(form, "code"),
    labels: { fr: str(form, "label_fr"), en: str(form, "label_en") },
    is_active: form.get("is_active") === "on",
  };
  for (const k of ["prefix", "kind", "review_days", "duration", "unit", "trigger", "legal_basis"]) {
    if (form.has(k)) body[k] = str(form, k);
  }
  if (kind === "rules") body.extend_to_working_day = form.get("extend_to_working_day") === "on";
  return run(() => request("POST", `/legal/references/${encodeURIComponent(kind)}`, body));
}
