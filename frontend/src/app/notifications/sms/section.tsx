"use client";

import { useActionState } from "react";
import { MessageSquareText, Save, Send } from "lucide-react";

import { ActionForm, Field, FormAlert, Select, fieldError, type FormState } from "@/components/form";

import { savePreferences, sendTest, type SmsOutbox } from "./actions";

const CHANNELS = [
  { value: "none", label: "Seulement dans Omni" },
  { value: "sms", label: "SMS" },
  { value: "whatsapp", label: "WhatsApp" },
];
const STATUS_CLASS = { sent: "text-green-700", failed: "text-red-700", queued: "text-muted" } as const;

/** Add-on notifications_sms_whatsapp: my channel and number, a test send, and the outbox. */
export function SmsSection({ entityId, data, all }: { entityId: number; data: SmsOutbox; all: boolean }) {
  const [prefs, savePrefs, saving] = useActionState<FormState, FormData>(savePreferences, {});
  const [test, runTest, testing] = useActionState<FormState, FormData>(sendTest, {});
  const when = new Intl.DateTimeFormat("fr", { dateStyle: "short", timeStyle: "short" });
  return (
    <section className="card mt-6 flex flex-col gap-4 p-4" aria-labelledby="sms-title">
      <h2 id="sms-title" className="flex items-center gap-2 font-semibold">
        <MessageSquareText className="size-4" aria-hidden /> SMS et WhatsApp
      </h2>
      {data.me.provider === "demo" && (
        <p className="rounded border border-dashed border-line p-2 text-sm text-muted">
          Mode démonstration : aucun message ne part vraiment, ils sont seulement inscrits dans le journal ci-dessous.
        </p>
      )}
      <FormAlert state={prefs} />
      <ActionForm
        key={`${data.me.channel}-${data.me.phone}`}
        action={savePrefs}
        state={prefs}
        className="flex flex-wrap items-end gap-3"
      >
        <input type="hidden" name="entity" value={entityId} />
        <Select
          id="sms-channel"
          name="channel"
          label="Recevoir aussi mes notifications par"
          defaultValue={data.me.channel}
          options={CHANNELS}
        />
        <Field
          id="sms-phone"
          name="phone"
          type="tel"
          label="Mon numéro"
          placeholder="+237 6 99 00 00 00"
          defaultValue={data.me.phone}
          autoComplete="tel"
          error={fieldError(prefs, "phone")}
        />
        <button type="submit" className="btn-primary" disabled={saving}>
          <Save className="size-4" aria-hidden /> Enregistrer
        </button>
      </ActionForm>
      <FormAlert state={test} />
      <ActionForm action={runTest} state={test}>
        <input type="hidden" name="entity" value={entityId} />
        <button type="submit" className="btn-secondary w-fit" disabled={testing || !data.me.phone}>
          <Send className="size-4" aria-hidden /> M&apos;envoyer un message de test
        </button>
      </ActionForm>
      <div>
        <div className="mb-2 flex items-center justify-between">
          <h3 className="text-sm font-medium">{all ? "Tous les envois de l'entité" : "Mes derniers envois"}</h3>
          {data.admin && (
            <a className="text-sm text-brand hover:underline" href={all ? "/notifications" : "/notifications?sms=all"}>
              {all ? "Voir seulement les miens" : "Voir tous les envois"}
            </a>
          )}
        </div>
        {data.results.length === 0 ? (
          <p className="text-sm text-muted">Aucun message envoyé pour l&apos;instant.</p>
        ) : (
          <ul className="divide-y divide-line rounded border border-line">
            {data.results.map((m) => (
              <li key={m.id} className="flex flex-wrap items-baseline gap-x-3 px-3 py-2 text-sm">
                <span className="font-medium">{m.channel === "sms" ? "SMS" : "WhatsApp"}</span>
                <span className="tabular-nums">{m.phone}</span>
                {all && m.recipient && <span className="text-muted">{m.recipient}</span>}
                <span className="min-w-0 flex-1 truncate" title={m.body}>
                  {m.body}
                </span>
                <span className={STATUS_CLASS[m.status]} title={m.error || undefined}>
                  {m.status === "sent" ? "Envoyé" : m.status === "failed" ? "Échec" : "En attente"}
                </span>
                <time className="text-muted" dateTime={m.created_at}>
                  {when.format(new Date(m.created_at))}
                </time>
                {m.error && <span className="basis-full text-xs text-red-700">{m.error}</span>}
              </li>
            ))}
          </ul>
        )}
      </div>
    </section>
  );
}
