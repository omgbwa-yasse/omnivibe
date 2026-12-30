"use server";

import { revalidatePath } from "next/cache";

import type { FormState } from "@/components/form";
import { toFormState } from "@/lib/actions";
import { request } from "@/lib/api";

export async function switchAddon(_prev: FormState, form: FormData): Promise<FormState> {
  const association = String(form.get("association") ?? "");
  const slug = String(form.get("slug") ?? "");
  if (!/^\d+$/.test(association)) return { error: "Invalid association" };
  try {
    await request("POST", `/associations/associations/${association}/addons`, {
      addon: String(form.get("addon") ?? ""),
      enabled: form.get("enabled") === "true",
    });
  } catch (err) {
    const state = await toFormState(err);
    return { error: Object.values(state.fields ?? {}).flat()[0] ?? state.error };
  }
  revalidatePath(`/association/${slug}`, "layout");
  return {};
}
