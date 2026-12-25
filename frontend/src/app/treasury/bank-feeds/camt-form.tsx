"use client";

import { useActionState } from "react";

import { type CamtResult, uploadCamt } from "./actions";

/** File field + button to import a CAMT.053 statement. */
export function CamtForm({ account }: { account: string }) {
  const [state, action, pending] = useActionState<CamtResult, FormData>(uploadCamt, {});
  return (
    <form action={action} className="flex flex-wrap items-center gap-2">
      <input type="hidden" name="account" value={account} />
      <label className="text-sm">
        <span className="sr-only">Relevé CAMT.053</span>
        <input type="file" name="file" accept=".xml,application/xml,text/xml" required className="text-sm" />
      </label>
      <button type="submit" className="btn-secondary" disabled={pending}>
        {pending ? "…" : "Importer le relevé CAMT.053"}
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
