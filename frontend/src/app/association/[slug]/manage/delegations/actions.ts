"use server";

import { revalidatePath } from "next/cache";

import type { FormState } from "@/components/form";
import { getT } from "@/i18n/server";
import { toFormState } from "@/lib/actions";
import { request } from "@/lib/api";

const idOf = (form: FormData, name: string) => {
  const v = String(form.get(name) ?? "");
  return /^\d+$/.test(v) ? v : null;
};

export async function delegateArea(_prev: FormState, form: FormData): Promise<FormState> {
  const association = idOf(form, "association");
  if (!association) return { error: "Invalid association" };
  const { locale } = await getT();
  try {
    await request("POST", `/associations_portal/manage/${association}/delegations`, {
      member_id: String(form.get("member_id") ?? ""),
      area: String(form.get("area") ?? ""),
      valid_until: String(form.get("valid_until") ?? "") || null,
    });
  } catch (error) {
    return toFormState(error);
  }
  revalidatePath("/association/[slug]/manage/delegations", "page");
  return { ok: locale === "en" ? "Right delegated." : "Droit délégué." };
}

export async function revokeDelegation(form: FormData): Promise<void> {
  const association = idOf(form, "association");
  const id = idOf(form, "id");
  if (!association || !id) return;
  await request("POST", `/associations_portal/manage/${association}/delegations/${id}/revoke`, {});
  revalidatePath("/association/[slug]/manage/delegations", "page");
}
