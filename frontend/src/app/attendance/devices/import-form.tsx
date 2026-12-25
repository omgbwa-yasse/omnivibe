"use client";

import { useActionState } from "react";

import { type ImportResult, importLogs } from "./actions";

/** File field + button to import the logs exported from a terminal. */
export function ImportForm({ device, entity }: { device: number; entity: number }) {
  const [state, action, pending] = useActionState<ImportResult, FormData>(importLogs, {});
  return (
    <form action={action} className="flex flex-wrap items-center gap-2">
      <input type="hidden" name="device" value={device} />
      <input type="hidden" name="entity" value={entity} />
      <label className="text-sm">
        <span className="sr-only">Fichier de la pointeuse</span>
        <input type="file" name="file" accept=".dat,.txt,.csv,text/plain,text/csv" required className="text-sm" />
      </label>
      <button type="submit" className="btn-secondary" disabled={pending}>
        {pending ? "…" : "Importer le fichier"}
      </button>
      {state.error && (
        <span role="alert" className="text-sm text-danger">
          {state.error}
        </span>
      )}
      {state.ok && (
        <span role="status" className="text-sm text-success">
          {state.ok}
        </span>
      )}
    </form>
  );
}
