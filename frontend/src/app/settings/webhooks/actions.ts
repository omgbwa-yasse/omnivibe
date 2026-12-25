"use server";

import { refresh } from "next/cache";

import type { FormState } from "@/components/form";
import { getT } from "@/i18n/server";
import { toFormState } from "@/lib/actions";
import { request, type DeliveryRow } from "@/lib/api";

export type HookState = FormState & { secret?: string };

export async function createWebhook(_prev: HookState, form: FormData): Promise<HookState> {
  try {
    const r = await request<{ secret: string }>("POST", "/webhooks", {
      entity: Number(form.get("entity_id")),
      name: String(form.get("name") ?? ""),
      url: String(form.get("url") ?? ""),
      events: form.get("all") === "on" ? [] : form.getAll("events").map(String),
    });
    refresh();
    return { secret: r.secret, ok: (await getT()).t("webhooks.created") };
  } catch (err) {
    return toFormState(err);
  }
}

export async function webhookAction(_prev: HookState, form: FormData): Promise<HookState> {
  const id = Number(form.get("id"));
  const what = String(form.get("what") ?? "");
  const { t } = await getT();
  try {
    if (what === "ping") {
      const d = await request<DeliveryRow>("POST", `/webhooks/${id}/ping`);
      refresh();
      return d.status === "success"
        ? { ok: t("webhooks.pingOk", { code: d.response_code }) }
        : { error: t("webhooks.pingFailed", { error: d.error }) };
    }
    if (what === "rotate") {
      const r = await request<{ secret: string }>("POST", `/webhooks/${id}/rotate`);
      return { secret: r.secret };
    }
    await request("PATCH", `/webhooks/${id}`, { is_active: what === "enable" });
    refresh();
    return { ok: t(what === "enable" ? "webhooks.enabled" : "webhooks.disabled") };
  } catch (err) {
    return toFormState(err);
  }
}
