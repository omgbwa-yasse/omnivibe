"use server";

import { refresh } from "next/cache";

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

/** F01.1 — create a unit. */
export async function createUnit(_prev: FormState, form: FormData): Promise<FormState> {
  const body = formObject(form, ["entity_id", "name", "code", "parent_id"]);
  return run(() => request("POST", "/org/units", { ...body, parent_id: body.parent_id || null }), "org.saved");
}

/** F01.2 / F01.3 — rename or move a unit. */
export async function updateUnit(_prev: FormState, form: FormData): Promise<FormState> {
  const id = String(form.get("id"));
  const body = formObject(form, ["name", "code", "parent_id"]);
  return run(
    () => request("PATCH", `/org/units/${encodeURIComponent(id)}`, { ...body, parent_id: body.parent_id || null }),
    "org.saved",
  );
}

/** F01.4, F01.5, F02.3 — archive or restore a unit or a position. */
export async function toggleArchive(_prev: FormState, form: FormData): Promise<FormState> {
  const kind = form.get("kind") === "position" ? "positions" : "units";
  const action = form.get("action") === "restore" ? "restore" : "archive";
  const id = encodeURIComponent(String(form.get("id")));
  return run(() => request("POST", `/org/${kind}/${id}/${action}`), "org.saved");
}

/** F02.1 — create a position. */
export async function createPosition(_prev: FormState, form: FormData): Promise<FormState> {
  return run(() => request("POST", "/org/positions", formObject(form, ["unit_id", "title"])), "org.saved");
}

/** F03.1 / F03.2 — assign a person to a position (or name an interim holder). */
export async function assign(_prev: FormState, form: FormData): Promise<FormState> {
  const body = formObject(form, ["position_id", "user_id", "kind", "starts_on", "ends_on", "note"]);
  return run(() => request("POST", "/org/assignments", body), "org.assigned");
}

/** F03.3 — end an assignment. */
export async function endAssignment(_prev: FormState, form: FormData): Promise<FormState> {
  const id = encodeURIComponent(String(form.get("id")));
  return run(() => request("POST", `/org/assignments/${id}/end`, formObject(form, ["ends_on"])), "org.ended");
}
