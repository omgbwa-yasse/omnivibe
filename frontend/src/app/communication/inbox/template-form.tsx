"use client";

import { useActionState, useState } from "react";

import { type ActionResult, sendTemplate } from "./actions";

export type MetaTemplate = { key: string; name: string; language: string; body: string; params: number };

/** Outside WhatsApp's 24-hour window only an approved template can start the conversation again. */
export function TemplateForm({ id, templates }: { id: number; templates: MetaTemplate[] }) {
  const [state, run, pending] = useActionState<ActionResult, FormData>(sendTemplate, {});
  const [key, setKey] = useState(templates[0]?.key ?? "");
  const t = templates.find((x) => x.key === key);
  if (templates.length === 0)
    return (
      <p className="border-t border-line p-3 text-sm text-muted">
        Aucun modèle approuvé : synchronisez les modèles dans les comptes WhatsApp et Meta.
      </p>
    );
  return (
    <form action={run} className="flex flex-col gap-2 border-t border-line p-3" aria-busy={pending}>
      <input type="hidden" name="id" value={id} />
      {state.error && (
        <p role="alert" className="text-sm text-danger">
          {state.error}
        </p>
      )}
      <label className="flex flex-col gap-1 text-sm">
        Modèle WhatsApp approuvé
        <select name="template" className="input" value={key} onChange={(e) => setKey(e.target.value)}>
          {templates.map((x) => (
            <option key={x.key} value={x.key}>
              {x.name} ({x.language})
            </option>
          ))}
        </select>
      </label>
      {t && <p className="rounded bg-line/30 p-2 text-sm whitespace-pre-wrap">{t.body}</p>}
      {t &&
        Array.from({ length: t.params }, (_, i) => (
          <label key={`${t.key}-${i}`} className="flex items-center gap-2 text-sm">
            <span className="w-24 shrink-0">{`{{${i + 1}}}`}</span>
            <input name="param" required className="input" />
          </label>
        ))}
      <button type="submit" className="btn-primary self-start" disabled={pending}>
        Envoyer le modèle
      </button>
    </form>
  );
}
