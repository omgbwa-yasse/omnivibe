"use server";

import { revalidatePath } from "next/cache";

import type { FormState } from "@/components/form";
import { toFormState } from "@/lib/actions";
import { request } from "@/lib/api";

const PAGE = "/settings/stockage";

async function run(fn: () => Promise<unknown>): Promise<FormState> {
  try {
    await fn();
  } catch (err) {
    return toFormState(err);
  }
  revalidatePath(PAGE);
  return { ok: "✓" };
}

/** Create or edit a space; empty secret fields keep the stored value. */
export async function saveSpace(_prev: FormState, form: FormData): Promise<FormState> {
  const id = String(form.get("id") ?? "");
  const options: Record<string, string> = {};
  const secrets: Record<string, string> = {};
  for (const [k, v] of form.entries()) {
    if (k.startsWith("opt:")) options[k.slice(4)] = String(v);
    if (k.startsWith("sec:") && String(v)) secrets[k.slice(4)] = String(v);
  }
  const body = {
    name: String(form.get("name") ?? ""),
    provider: String(form.get("provider") ?? ""),
    options,
    secrets,
    is_default: form.get("is_default") === "on",
    is_active: form.get("is_active") === "on",
    ...(form.get("mirrors_shown")
      ? { mirror_ids: form.getAll("mirror").map(Number), mirror_mode: String(form.get("mirror_mode") ?? "async") }
      : {}),
  };
  return run(() =>
    id
      ? request("PATCH", `/storage/spaces/${encodeURIComponent(id)}`, body)
      : request("POST", "/storage/spaces", { ...body, entity_id: Number(form.get("entity_id")) }),
  );
}

export async function checkSpace(_prev: FormState, form: FormData): Promise<FormState> {
  return run(() => request("POST", `/storage/spaces/${Number(form.get("id"))}/check`));
}

export async function backfillSpace(_prev: FormState, form: FormData): Promise<FormState> {
  return run(() => request("POST", `/storage/spaces/${Number(form.get("id"))}/backfill`));
}

export async function syncSpace(_prev: FormState, form: FormData): Promise<FormState> {
  return run(() => request("POST", `/storage/spaces/${Number(form.get("id"))}/sync`));
}

export async function deleteSpace(_prev: FormState, form: FormData): Promise<FormState> {
  return run(() => request("DELETE", `/storage/spaces/${Number(form.get("id"))}`));
}

export async function assign(_prev: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    request("POST", "/storage/assignments", {
      entity_id: Number(form.get("entity_id")),
      app: String(form.get("app") ?? ""),
      purpose: String(form.get("purpose") ?? ""),
      space_id: Number(form.get("space_id") || 0),
    }),
  );
}

export async function unassign(_prev: FormState, form: FormData): Promise<FormState> {
  return run(() => request("DELETE", `/storage/assignments/${Number(form.get("id"))}`));
}
