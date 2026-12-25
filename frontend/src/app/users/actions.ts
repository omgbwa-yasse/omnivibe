"use server";

import { refresh } from "next/cache";
import { redirect } from "next/navigation";

import type { FormState } from "@/components/form";
import { getT } from "@/i18n/server";
import { formObject, toFormState } from "@/lib/actions";
import { request } from "@/lib/api";

async function run(call: () => Promise<unknown>, okKey: string): Promise<FormState> {
  try {
    await call();
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: (await getT()).t(okKey) };
}

/** F01.2 — create an account (and its first assignment). */
export async function createUser(_prev: FormState, form: FormData): Promise<FormState> {
  const body = formObject(form, [
    "entity_id",
    "username",
    "password",
    "first_name",
    "last_name",
    "email",
    "position_id",
  ]);
  let id: number;
  try {
    id = (await request<{ id: number }>("POST", "/users", body)).id;
  } catch (err) {
    return toFormState(err);
  }
  redirect(`/users/${id}`);
}

/** F01.3 — deactivate or reactivate; F01.4 — new password. */
export async function accountAction(_prev: FormState, form: FormData): Promise<FormState> {
  const id = encodeURIComponent(String(form.get("id")));
  const entity = encodeURIComponent(String(form.get("entity_id")));
  const action = String(form.get("action"));
  if (!["deactivate", "reactivate", "password"].includes(action)) return { error: "?" };
  return run(
    () => request("POST", `/users/${id}/${action}?entity=${entity}`, formObject(form, ["password"])),
    "users.saved",
  );
}

/** F01.5 — names and email. */
export async function updateProfile(_prev: FormState, form: FormData): Promise<FormState> {
  const id = encodeURIComponent(String(form.get("id")));
  const entity = encodeURIComponent(String(form.get("entity_id")));
  return run(
    () => request("PATCH", `/users/${id}?entity=${entity}`, formObject(form, ["first_name", "last_name", "email"])),
    "users.saved",
  );
}

/** F03.1 — give (or deny) a right to a position or a person. */
export async function addGrant(_prev: FormState, form: FormData): Promise<FormState> {
  const body: Record<string, unknown> = formObject(form, [
    "entity_id",
    "permission",
    "position_id",
    "user_id",
    "scope",
    "valid_from",
    "valid_until",
  ]);
  body.deny = form.get("deny") === "on";
  return run(() => request("POST", "/grants", body), "users.grantAdded");
}

/** F03.2 — withdraw a right. */
export async function removeGrant(_prev: FormState, form: FormData): Promise<FormState> {
  return run(() => request("DELETE", `/grants/${encodeURIComponent(String(form.get("id")))}`), "users.grantRemoved");
}
