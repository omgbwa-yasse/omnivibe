"use server";

import { revalidatePath } from "next/cache";

import type { FormState } from "@/components/form";
import { toFormState } from "@/lib/actions";
import { request } from "@/lib/api";

const PAGE = "/settings/domaines-valeur";

async function run(fn: () => Promise<unknown>): Promise<FormState> {
  try {
    await fn();
  } catch (err) {
    return toFormState(err);
  }
  revalidatePath(PAGE);
  return { ok: "✓" };
}

const url = (form: FormData, id?: string) =>
  `/value-domains/${encodeURIComponent(String(form.get("key")))}/values${id ? `/${encodeURIComponent(id)}` : ""}` +
  `?entity=${Number(form.get("entity_id"))}`;

/** Add a value, or rename / reorder an existing one. */
export async function saveValue(_prev: FormState, form: FormData): Promise<FormState> {
  const id = String(form.get("id") ?? "");
  const body = { label: String(form.get("label") ?? ""), order: Number(form.get("order") || 0) };
  return run(() =>
    id
      ? request("PATCH", url(form, id), body)
      : request("POST", url(form), {
          ...body,
          code: String(form.get("code") ?? ""),
          entity_id: Number(form.get("entity_id")),
        }),
  );
}

/** Activate or deactivate a value (a value in use is deactivated, never deleted). */
export async function toggleValue(_prev: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    request("PATCH", url(form, String(form.get("id"))), { is_active: form.get("is_active") === "true" }),
  );
}

export async function deleteValue(_prev: FormState, form: FormData): Promise<FormState> {
  return run(() => request("DELETE", url(form, String(form.get("id")))));
}

/** New free domain (closed list without a table of its own) for one application. */
export async function createDomain(_prev: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    request("POST", "/value-domains", {
      entity_id: Number(form.get("entity_id")),
      module: String(form.get("module") ?? ""),
      name: String(form.get("name") ?? ""),
      code: String(form.get("code") ?? ""),
      description: String(form.get("description") ?? ""),
    }),
  );
}
