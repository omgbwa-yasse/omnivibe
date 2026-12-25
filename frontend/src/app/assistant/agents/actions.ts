"use server";

import { refresh } from "next/cache";

import type { FormState } from "@/components/form";
import { formObject, toFormState } from "@/lib/actions";
import { request } from "@/lib/api";

async function run(call: () => Promise<unknown>, ok: string): Promise<FormState> {
  try {
    await call();
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok };
}

/** Create (no id) or change an agent. */
export async function saveAgent(_prev: FormState, form: FormData): Promise<FormState> {
  const data: Record<string, unknown> = formObject(form, ["name", "handle", "instructions", "frequency", "hour", "weekday"]);
  data.is_active = form.get("is_active") === "on";
  const id = String(form.get("id") ?? "");
  return run(
    () =>
      id
        ? request("PATCH", `/ai_agents/agents/${encodeURIComponent(id)}`, data)
        : request("POST", `/ai_agents/agents?entity=${encodeURIComponent(String(form.get("entity")))}`, data),
    "Agent enregistré.",
  );
}

export async function runAgent(_prev: FormState, form: FormData): Promise<FormState> {
  return run(
    () => request("POST", `/ai_agents/agents/${encodeURIComponent(String(form.get("id")))}/run`, {}),
    "Agent exécuté : le compte rendu est dans vos notifications.",
  );
}

export async function deleteAgent(_prev: FormState, form: FormData): Promise<FormState> {
  return run(
    () => request("DELETE", `/ai_agents/agents/${encodeURIComponent(String(form.get("id")))}`),
    "Agent supprimé.",
  );
}
