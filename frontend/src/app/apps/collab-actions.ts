"use server";

import { revalidatePath } from "next/cache";

import type { FormState } from "@/components/form";
import { toFormState } from "@/lib/actions";
import { request, upload } from "@/lib/api";

const ENDPOINT = /^[a-z0-9_]+(\/[a-z0-9_-]+)+$/;

function target(form: FormData): { base: string; page: string } | null {
  const endpoint = String(form.get("__endpoint") ?? "");
  const id = String(form.get("__id") ?? "");
  if (!ENDPOINT.test(endpoint) || !/^[0-9a-f-]{1,64}$/i.test(id)) return null;
  return { base: `/${endpoint}/${id}`, page: String(form.get("__page") ?? "/") };
}

async function call(form: FormData, run: (base: string) => Promise<unknown>, ok: string): Promise<FormState> {
  const t = target(form);
  if (!t) return { error: "Invalid record" };
  try {
    await run(t.base);
  } catch (err) {
    return toFormState(err);
  }
  revalidatePath(t.page);
  return { ok };
}

/** Message to the followers (`comment`) or internal note (`note`). */
export async function postMessage(_prev: FormState, form: FormData): Promise<FormState> {
  return call(
    form,
    (b) =>
      request("POST", `${b}/thread`, {
        text: String(form.get("text") ?? ""),
        kind: String(form.get("kind") ?? "note"),
      }),
    "✓",
  );
}

export async function planActivity(_prev: FormState, form: FormData): Promise<FormState> {
  return call(
    form,
    (b) =>
      request("POST", `${b}/activities`, {
        kind: String(form.get("kind") ?? "todo"),
        summary: String(form.get("summary") ?? ""),
        due_date: String(form.get("due_date") ?? ""),
        assignee_id: form.get("assignee_id") ? Number(form.get("assignee_id")) : undefined,
        note: String(form.get("note") ?? ""),
      }),
    "✓",
  );
}

export async function markDone(_prev: FormState, form: FormData): Promise<FormState> {
  const aid = String(form.get("aid") ?? "");
  if (!/^\d+$/.test(aid)) return { error: "Invalid activity" };
  const cancel = form.get("cancel") === "1";
  return call(
    form,
    (b) =>
      cancel
        ? request("DELETE", `${b}/activities/${aid}/done`)
        : request("POST", `${b}/activities/${aid}/done`, { feedback: String(form.get("feedback") ?? "") }),
    "✓",
  );
}

export async function toggleFollow(_prev: FormState, form: FormData): Promise<FormState> {
  return call(form, (b) => request("POST", `${b}/follow`, { follow: form.get("follow") === "1" }), "✓");
}

export async function addAttachment(_prev: FormState, form: FormData): Promise<FormState> {
  const file = form.get("file");
  if (!(file instanceof File) || !file.size) return { error: "—", fields: { file: ["Choisissez un fichier."] } };
  const body = new FormData();
  body.set("file", file);
  return call(form, (b) => upload(`${b}/attachments`, body), "✓");
}

export async function removeAttachment(_prev: FormState, form: FormData): Promise<FormState> {
  const aid = String(form.get("aid") ?? "");
  if (!/^\d+$/.test(aid)) return { error: "Invalid file" };
  return call(form, (b) => request("DELETE", `${b}/attachments/${aid}`), "✓");
}
