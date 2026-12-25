"use client";

import { useActionState, useState } from "react";
import { Plus, Send, Trash2 } from "lucide-react";

import { FormAlert, type FormState } from "@/components/form";

import { createSignRequest } from "./actions";

/** A PDF, a title, and the people who sign it (name + email or phone). */
export function NewSignRequest({ entityId }: { entityId: number }) {
  const [state, action, pending] = useActionState<FormState, FormData>(createSignRequest, {});
  const [rows, setRows] = useState([1]);
  return (
    <form action={action} className="flex flex-col gap-3">
      <input type="hidden" name="entity" value={entityId} />
      <FormAlert state={state} />
      <label className="flex flex-col gap-1 text-sm">
        <span className="font-medium">Document PDF</span>
        <input type="file" name="file" accept="application/pdf,.pdf" required className="input" />
      </label>
      <label className="flex flex-col gap-1 text-sm">
        <span className="font-medium">Titre</span>
        <input name="title" required maxLength={200} className="input" placeholder="Contrat de bail — Mme Ngo" />
      </label>
      <label className="flex flex-col gap-1 text-sm">
        <span className="font-medium">Message aux signataires (facultatif)</span>
        <textarea name="message" maxLength={500} rows={2} className="input" />
      </label>
      <fieldset className="flex flex-col gap-2">
        <legend className="mb-1 text-sm font-medium">Signataires</legend>
        {rows.map((key, i) => (
          <div key={key} className="grid grid-cols-[1fr_1fr_auto] gap-2 sm:grid-cols-[1fr_1fr_0.8fr_auto]">
            <input
              name="signer_name"
              required
              aria-label={`Nom du signataire ${i + 1}`}
              placeholder="Nom"
              className="input"
            />
            <input
              name="signer_email"
              type="email"
              aria-label={`Courriel du signataire ${i + 1}`}
              placeholder="Courriel"
              className="input"
            />
            <input
              name="signer_phone"
              type="tel"
              aria-label={`Téléphone du signataire ${i + 1}`}
              placeholder="ou téléphone"
              className="input col-span-2 sm:col-span-1"
            />
            <button
              type="button"
              className="btn-secondary"
              aria-label={`Retirer le signataire ${i + 1}`}
              disabled={rows.length === 1}
              onClick={() => setRows(rows.filter((k) => k !== key))}
            >
              <Trash2 className="size-4" aria-hidden />
            </button>
          </div>
        ))}
        {rows.length < 10 && (
          <button
            type="button"
            className="btn-secondary w-fit"
            onClick={() => setRows([...rows, Math.max(...rows) + 1])}
          >
            <Plus className="size-4" aria-hidden /> Ajouter un signataire
          </button>
        )}
      </fieldset>
      <button type="submit" className="btn-primary w-fit" disabled={pending}>
        <Send className="size-4" aria-hidden /> Envoyer pour signature
      </button>
    </form>
  );
}
