"use client";

import { useActionState } from "react";

import { ActionForm, type FormState } from "@/components/form";

import { publicationOp, refreshComments } from "./actions";

export function Problem({ state }: { state: FormState }) {
  return state.error ? (
    <p role="alert" className="text-sm text-danger-text">
      {state.error}
    </p>
  ) : null;
}

export type Op = { op: string; label: string; confirm?: string };

/** The buttons of one publication. */
export function PublicationOps({ id, ops }: { id: number; ops: Op[] }) {
  const [state, run, pending] = useActionState<FormState, FormData>(publicationOp, {});
  return (
    <ActionForm action={run} state={state} className="flex flex-wrap items-center gap-2" aria-busy={pending}>
      <input type="hidden" name="id" value={id} />
      {ops.map((o) => (
        <button
          key={o.op}
          type="submit"
          name="op"
          value={o.op}
          className="btn-secondary"
          disabled={pending}
          onClick={(e) => {
            if (o.confirm && !window.confirm(o.confirm)) e.preventDefault();
          }}
        >
          {o.label}
        </button>
      ))}
      <Problem state={state} />
    </ActionForm>
  );
}

export function RefreshButton({ label }: { label: string }) {
  const [state, run, pending] = useActionState<FormState, FormData>(refreshComments, {});
  return (
    <form action={run} className="flex items-center gap-2" aria-busy={pending}>
      {state.ok && (
        <span role="status" className="text-sm text-muted">
          {state.ok}
        </span>
      )}
      <Problem state={state} />
      <button type="submit" className="btn-secondary" disabled={pending}>
        {label}
      </button>
    </form>
  );
}
