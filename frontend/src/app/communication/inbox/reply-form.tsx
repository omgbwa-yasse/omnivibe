"use client";

import { useActionState } from "react";

import { type ActionResult, act } from "./actions";

/** Answer box of the thread: free text and/or a canned response, sent through the conversation's channel. */
export function ReplyForm({
  id,
  canned,
  allowed,
}: {
  id: number;
  canned: { shortcut: string; name: string }[];
  allowed: string[];
}) {
  const [state, run, pending] = useActionState<ActionResult, FormData>(act, {});
  return (
    <form action={run} className="flex flex-col gap-2 border-t border-line p-3" aria-busy={pending}>
      <input type="hidden" name="id" value={id} />
      {state.error && (
        <p role="alert" className="text-sm text-danger">
          {state.error}
        </p>
      )}
      <label htmlFor="reply-text" className="sr-only">
        Réponse
      </label>
      <textarea id="reply-text" name="text" rows={3} className="input" placeholder="Votre réponse…" />
      <div className="flex flex-wrap items-center gap-2">
        <label className="flex items-center gap-1 text-sm">
          Réponse type
          <select name="canned" className="input w-auto" defaultValue="">
            <option value="">—</option>
            {canned.map((c) => (
              <option key={c.shortcut} value={c.shortcut}>
                /{c.shortcut} · {c.name}
              </option>
            ))}
          </select>
        </label>
        <button type="submit" name="op" value="reply" className="btn-primary" disabled={pending}>
          Envoyer
        </button>
        <button type="submit" name="op" value="note" className="btn-secondary" disabled={pending}>
          Note interne
        </button>
        {allowed.includes("resolve") && (
          <span className="ml-auto flex items-center gap-1 text-sm">
            <select name="satisfaction" className="input w-auto" defaultValue="" aria-label="Satisfaction">
              <option value="">Satisfaction</option>
              {[5, 4, 3, 2, 1].map((n) => (
                <option key={n} value={n}>
                  {n} / 5
                </option>
              ))}
            </select>
            <button type="submit" name="op" value="resolve" className="btn-secondary" disabled={pending}>
              Résoudre
            </button>
          </span>
        )}
        {allowed.includes("reopen") && (
          <button type="submit" name="op" value="reopen" className="btn-secondary ml-auto" disabled={pending}>
            Rouvrir
          </button>
        )}
      </div>
    </form>
  );
}
