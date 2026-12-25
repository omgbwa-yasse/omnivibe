"use client";

import { useActionState } from "react";

import { type ApplyResult, applyJob } from "../actions";

/** Application form: identity, CV, consent to the privacy notice. */
export function ApplyForm({
  entity,
  number,
  source,
  privacy,
  extensions,
  maxMb,
}: {
  entity: number;
  number: string;
  source: string;
  privacy: string;
  extensions: string;
  maxMb: number;
}) {
  const [state, action, pending] = useActionState<ApplyResult, FormData>(applyJob, {});
  if (state.ok) {
    return (
      <p role="status" className="card p-6 text-center text-success">
        {state.ok}
      </p>
    );
  }
  const accept = extensions
    .split(",")
    .map((e) => `.${e.trim()}`)
    .join(",");
  return (
    <form action={action} className="card flex flex-col gap-3 p-4">
      <h2 className="font-medium">Postuler</h2>
      <input type="hidden" name="$entity" value={entity} />
      <input type="hidden" name="$number" value={number} />
      <input type="hidden" name="source" value={source} />
      <input type="text" name="website" tabIndex={-1} autoComplete="off" className="hidden" aria-hidden />
      <div className="grid gap-3 sm:grid-cols-2">
        <label className="flex flex-col gap-1 text-sm">
          Nom
          <input name="last_name" required autoComplete="family-name" className="input" />
        </label>
        <label className="flex flex-col gap-1 text-sm">
          Prénoms
          <input name="first_names" autoComplete="given-name" className="input" />
        </label>
        <label className="flex flex-col gap-1 text-sm">
          Email
          <input type="email" name="email" autoComplete="email" className="input" />
        </label>
        <label className="flex flex-col gap-1 text-sm">
          Téléphone
          <input type="tel" name="phone" autoComplete="tel" className="input" />
        </label>
        <label className="flex flex-col gap-1 text-sm">
          Ville
          <input name="city" autoComplete="address-level2" className="input" />
        </label>
        <label className="flex flex-col gap-1 text-sm">
          CV ({extensions}, {maxMb} Mo au plus)
          <input type="file" name="cv" accept={accept} className="text-sm" />
        </label>
      </div>
      <p className="text-xs text-muted">Donnez au moins un email ou un téléphone.</p>
      <label className="flex items-start gap-2 text-sm">
        <input type="checkbox" name="consent" required className="mt-1" />
        <span>{privacy}</span>
      </label>
      <div className="flex flex-wrap items-center gap-2">
        <button type="submit" className="btn-primary" disabled={pending}>
          {pending ? "Envoi…" : "Envoyer ma candidature"}
        </button>
        {state.error && (
          <span role="alert" className="text-sm text-danger">
            {state.error}
          </span>
        )}
      </div>
    </form>
  );
}
