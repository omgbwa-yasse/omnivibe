"use server";

import { refresh } from "next/cache";

import type { FormState } from "@/components/form";
import { formObject, toFormState } from "@/lib/actions";
import { request } from "@/lib/api";

export type ProfileResult = { ok: true } | { ok: false; message: string };

const message = (err: unknown) => (err instanceof Error ? err.message : String(err));

/** F05 — set the rights of a profile (the positions holding it follow). */
export async function saveProfileRights(id: number, permissions: string[]): Promise<ProfileResult> {
  try {
    await request("PATCH", `/access-profiles/${id}`, { permissions });
  } catch (err) {
    return { ok: false, message: message(err) };
  }
  refresh();
  return { ok: true };
}

/** F05 — a custom profile of one application. */
export async function createProfile(_prev: FormState, form: FormData): Promise<FormState> {
  const body = formObject(form, ["entity_id", "module", "label", "copy"]);
  try {
    await request("POST", "/access-profiles", {
      entity_id: body.entity_id,
      module: body.module,
      label: body.label,
      permissions: body.copy ? String(body.copy).split(",").filter(Boolean) : [],
    });
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: "Profil créé." };
}

export async function deleteProfile(_prev: FormState, form: FormData): Promise<FormState> {
  try {
    await request("DELETE", `/access-profiles/${Number(form.get("id"))}`);
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: "Profil supprimé." };
}

/** F05 — give a position a profile (one per application; it replaces the previous one). */
export async function assignProfile(_prev: FormState, form: FormData): Promise<FormState> {
  const body = formObject(form, ["position_id", "profile_id", "scope"]);
  try {
    await request("POST", "/profile-assignments", body);
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: "Profil donné au poste." };
}

export async function unassignProfile(_prev: FormState, form: FormData): Promise<FormState> {
  try {
    await request("DELETE", `/profile-assignments/${Number(form.get("id"))}`);
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: "Profil retiré du poste." };
}
