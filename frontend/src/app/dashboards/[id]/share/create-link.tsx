"use client";

import { useActionState } from "react";

import { type ShareResult, createLink } from "./actions";

export function CreateLink({ id }: { id: string }) {
  const [state, action, pending] = useActionState<ShareResult, FormData>(createLink, {});
  const full = state.url && typeof window !== "undefined" ? `${window.location.origin}${state.url}` : state.url;
  return (
    <form action={action} className="flex flex-col gap-3">
      <input type="hidden" name="id" value={id} />
      <div className="flex flex-wrap items-end gap-2">
        <label className="flex flex-1 flex-col text-sm">
          Pour qui ?
          <input name="label" className="input" placeholder="Conseil d'administration" />
        </label>
        <label className="flex flex-col text-sm">
          Valable (jours)
          <input name="days" type="number" min={1} max={365} defaultValue={7} className="input w-28" />
        </label>
        <button className="btn-primary" disabled={pending}>
          {pending ? "…" : "Créer le lien"}
        </button>
      </div>
      {state.error && (
        <p role="alert" className="text-sm text-danger">
          {state.error}
        </p>
      )}
      {full && (
        <div role="status" className="flex flex-col gap-1 rounded border border-success p-3 text-sm">
          <span>Copiez ce lien maintenant : il ne sera plus affiché.</span>
          <input readOnly value={full} className="input font-mono" onFocus={(e) => e.currentTarget.select()} />
        </div>
      )}
    </form>
  );
}
