"use client";

import { useActionState } from "react";

import { acknowledge } from "./actions";

export function AckButton({ id }: { id: number }) {
  const [state, run, pending] = useActionState(acknowledge, {} as { error?: string });
  return (
    <form action={run} className="flex items-center gap-2">
      <input type="hidden" name="id" value={id} />
      <button type="submit" className="btn-primary self-start" disabled={pending}>
        J&apos;ai lu cette annonce
      </button>
      {state.error && <span className="text-sm text-danger">{state.error}</span>}
    </form>
  );
}
