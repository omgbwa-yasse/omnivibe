"use server";

import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";

import type { FormState } from "@/components/form";
import { toFormState } from "@/lib/actions";
import { request } from "@/lib/api";
import { currentEntity } from "@/lib/entity";

/** Connect an account (the browser leaves for the login of the network), try with a demonstration page, disconnect. */
export async function accountOp(_prev: FormState, form: FormData): Promise<FormState> {
  const [op, value] = [String(form.get("op") ?? ""), String(form.get("value") ?? "")];
  if (!["start", "demo", "disconnect"].includes(op)) return { error: "?" };
  let url: string | undefined;
  try {
    const entity = await currentEntity();
    const out = await request<{ url?: string }>("POST", `/marketing_social_publish/accounts/${op}`, {
      entity: entity?.id,
      ...(op === "start" ? { provider: value } : op === "disconnect" ? { ref: value } : {}),
    });
    url = out.url;
  } catch (err) {
    const state = await toFormState(err);
    return { error: Object.values(state.fields ?? {}).flat()[0] ?? state.error };
  }
  if (url) redirect(url);
  revalidatePath("/marketing/social", "layout");
  return {};
}
