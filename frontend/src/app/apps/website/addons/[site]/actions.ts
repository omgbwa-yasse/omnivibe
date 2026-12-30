"use server";

import { revalidatePath } from "next/cache";

import type { FormState } from "@/components/form";
import { toFormState } from "@/lib/actions";
import { request } from "@/lib/api";

export async function switchSiteAddon(_prev: FormState, form: FormData): Promise<FormState> {
  const site = String(form.get("record") ?? "");
  if (!/^\d+$/.test(site)) return { error: "Invalid site" };
  try {
    await request("POST", `/website/sites/${site}/addons`, {
      addon: String(form.get("addon") ?? ""),
      enabled: form.get("enabled") === "true",
    });
  } catch (err) {
    const state = await toFormState(err);
    return { error: Object.values(state.fields ?? {}).flat()[0] ?? state.error };
  }
  revalidatePath(`/apps/website/addons/${site}`);
  return {};
}
