"use server";

import { refresh } from "next/cache";
import { redirect } from "next/navigation";

import type { FormState } from "@/components/form";
import { getT } from "@/i18n/server";
import { formObject, toFormState } from "@/lib/actions";
import { request, type AiConversation } from "@/lib/api";

export async function newConversation(form: FormData) {
  const c = await request<AiConversation>("POST", "/ai/conversations", { entity: Number(form.get("entity_id")) });
  redirect(`/assistant?c=${c.id}`);
}

/** A02, A03 — question and answer (tools run with the user's rights; writes wait for confirmation). */
export async function sendMessage(_prev: FormState, form: FormData): Promise<FormState> {
  try {
    await request("POST", `/ai/conversations/${Number(form.get("conversation"))}/messages`, {
      text: String(form.get("text") ?? ""),
    });
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: " " };
}

/** A05 / A06. */
export async function decideAction(_prev: FormState, form: FormData): Promise<FormState> {
  try {
    await request("POST", `/ai/tool-calls/${Number(form.get("call"))}/decide`, {
      confirm: form.get("decision") === "confirm",
      reason: String(form.get("reason") ?? ""),
    });
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return {};
}

export async function deleteConversation(form: FormData) {
  await request("DELETE", `/ai/conversations/${Number(form.get("conversation"))}`);
  redirect("/assistant");
}

/* ---- administration ---- */

export async function saveProvider(_prev: FormState, form: FormData): Promise<FormState> {
  try {
    await request("POST", "/ai/providers", {
      ...formObject(form, ["name", "driver", "base_url"]),
      entity: Number(form.get("entity_id")),
      api_key: String(form.get("api_key") ?? ""),
      is_local: form.get("is_local") === "on",
    });
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: (await getT()).t("ai.admin.saved") };
}

export async function testProvider(_prev: FormState, form: FormData): Promise<FormState> {
  const { t } = await getT();
  try {
    const r = await request<{ last_check_ok: boolean; last_error: string; discovered: string[] }>(
      "POST",
      `/ai/providers/${Number(form.get("provider"))}/test`,
    );
    refresh();
    return r.last_check_ok
      ? { ok: t("ai.admin.testOk", { models: r.discovered.slice(0, 8).join(", ") || "—" }) }
      : { error: t("ai.admin.testFailed", { error: r.last_error }) };
  } catch (err) {
    return toFormState(err);
  }
}

export async function addModel(_prev: FormState, form: FormData): Promise<FormState> {
  try {
    await request("POST", `/ai/providers/${Number(form.get("provider"))}/models`, {
      ...formObject(form, ["model_id", "label", "input_price", "output_price", "currency"]),
      supports_tools: form.get("supports_tools") === "on",
    });
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: (await getT()).t("ai.admin.saved") };
}

export async function saveProfile(_prev: FormState, form: FormData): Promise<FormState> {
  try {
    await request("PUT", `/ai/profiles/${String(form.get("code"))}`, {
      entity: Number(form.get("entity_id")),
      model_id: form.get("model_id") ? Number(form.get("model_id")) : null,
      fallback_id: form.get("fallback_id") ? Number(form.get("fallback_id")) : null,
      tools_enabled: form.get("tools_enabled") === "on",
    });
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: (await getT()).t("ai.admin.saved") };
}
