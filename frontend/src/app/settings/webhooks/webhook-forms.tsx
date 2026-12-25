"use client";

import { useActionState, useState } from "react";
import { Plus, Power, RefreshCw, Send } from "lucide-react";

import { ActionForm, Field, FormAlert, fieldError } from "@/components/form";
import { useT } from "@/i18n/client";
import type { WebhookRow } from "@/lib/api";

import { createWebhook, webhookAction, type HookState } from "./actions";

function Secret({ secret }: { secret: string }) {
  const { t } = useT();
  return (
    <div className="rounded-md border border-line bg-warning-subtle p-3 text-sm" role="status">
      <p className="mb-1 font-medium">{t("webhooks.secretOnce")}</p>
      <code className="break-all select-all">{secret}</code>
    </div>
  );
}

export function NewWebhookForm({
  entityId,
  events,
}: {
  entityId: number;
  events: { event: string; module: string }[];
}) {
  const { t } = useT();
  const [state, action, pending] = useActionState<HookState, FormData>(createWebhook, {});
  const [all, setAll] = useState(true);
  const err = (f: string) => fieldError(state, f);
  return (
    <ActionForm action={action} state={state} className="flex flex-col gap-3" noValidate>
      <FormAlert state={state} />
      {state.secret && <Secret secret={state.secret} />}
      <input type="hidden" name="entity_id" value={entityId} />
      <Field name="name" label={t("webhooks.name")} required error={err("name")} />
      <Field
        name="url"
        label={t("webhooks.url")}
        required
        type="url"
        placeholder="https://"
        hint={t("webhooks.urlHint")}
        error={err("url")}
      />
      <label className="flex items-center gap-2 text-sm">
        <input type="checkbox" name="all" checked={all} onChange={(e) => setAll(e.target.checked)} />
        {t("webhooks.allEvents")}
      </label>
      {!all && (
        <fieldset className="grid max-h-64 gap-1 overflow-y-auto rounded-md border border-line p-2 text-sm sm:grid-cols-2">
          <legend className="px-1 text-muted">{t("webhooks.events")}</legend>
          {events.map((e) => (
            <label key={e.event} className="flex items-center gap-2">
              <input type="checkbox" name="events" value={e.event} />
              <code className="text-xs">{e.event}</code>
            </label>
          ))}
        </fieldset>
      )}
      {err("events") && <span className="text-sm text-danger-text">{err("events")}</span>}
      <div>
        <button type="submit" className="btn-primary" disabled={pending}>
          <Plus className="size-4" aria-hidden /> {t("webhooks.add")}
        </button>
      </div>
    </ActionForm>
  );
}

export function WebhookActions({ hook }: { hook: WebhookRow }) {
  const { t } = useT();
  const [state, action, pending] = useActionState<HookState, FormData>(webhookAction, {});
  return (
    <form action={action} className="flex flex-col gap-2">
      <input type="hidden" name="id" value={hook.id} />
      <div className="flex flex-wrap gap-2">
        <button type="submit" name="what" value="ping" className="btn-secondary" disabled={pending}>
          <Send className="size-4" aria-hidden /> {t("webhooks.ping")}
        </button>
        <button
          type="submit"
          name="what"
          value={hook.is_active ? "disable" : "enable"}
          className="btn-secondary"
          disabled={pending}
          onClick={(e) => {
            if (hook.is_active && !window.confirm(t("webhooks.disableConfirm"))) e.preventDefault();
          }}
        >
          <Power className="size-4" aria-hidden /> {hook.is_active ? t("webhooks.disable") : t("webhooks.enable")}
        </button>
        <button
          type="submit"
          name="what"
          value="rotate"
          className="btn-secondary"
          disabled={pending}
          onClick={(e) => {
            if (!window.confirm(t("webhooks.rotateConfirm"))) e.preventDefault();
          }}
        >
          <RefreshCw className="size-4" aria-hidden /> {t("webhooks.rotate")}
        </button>
      </div>
      <FormAlert state={state} />
      {state.secret && <Secret secret={state.secret} />}
    </form>
  );
}
