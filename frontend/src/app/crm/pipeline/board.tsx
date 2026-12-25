"use client";

import Link from "next/link";
import { useRef, useState, useTransition } from "react";

import { closeCard, moveCard } from "./actions";

export type Card = {
  id: number;
  number: string;
  name: string;
  amount: string;
  currency: string;
  weighted: string;
  probability: string;
  account: string;
  owner: string;
  expected_close: string | null;
  next_activity_on: string | null;
  stalled: boolean;
  priority: number;
};
export type Column = { id: number; name: string; probability: string; cards: Card[]; count: number; amount: string };
export type Reason = { id: number; name: string };

const money = (v: string, currency: string) =>
  `${Number(v).toLocaleString("fr-FR", { maximumFractionDigits: 0 })} ${currency}`;

/** Kanban of a pipeline (monday CRM /  ): one column per open stage; drop a card to move it, or onto
 * « Gagné » / « Perdu » to close it. */
export function PipelineBoard({
  stages,
  canMove,
  canClose,
  reasons,
  currency,
}: {
  stages: Column[];
  canMove: boolean;
  canClose: boolean;
  reasons: Reason[];
  currency: string;
}) {
  const [error, setError] = useState("");
  const [over, setOver] = useState<string | null>(null);
  const [losing, setLosing] = useState<Card | null>(null);
  const [pending, start] = useTransition();
  const dragged = useRef<Card | null>(null);

  const drop = (target: string) => {
    const card = dragged.current;
    setOver(null);
    if (!card) return;
    setError("");
    if (target === "lose") return setLosing(card);
    start(async () => {
      const r = target === "win" ? await closeCard(card.id, "win") : await moveCard(card.id, Number(target));
      if (r.error) setError(r.error);
    });
  };

  const zone = (key: string) => ({
    onDragOver: (e: React.DragEvent) => {
      if (!canMove) return;
      e.preventDefault();
      setOver(key);
    },
    onDragLeave: () => setOver(null),
    onDrop: (e: React.DragEvent) => {
      e.preventDefault();
      drop(key);
    },
  });

  return (
    <div className="flex flex-col gap-3">
      {error && (
        <p role="alert" className="rounded-md border border-danger/40 bg-danger/10 px-3 py-2 text-sm text-danger">
          {error}
        </p>
      )}
      <div className="flex gap-3 overflow-x-auto pb-2" aria-busy={pending}>
        {stages.map((col) => (
          <section
            key={col.id}
            aria-label={col.name}
            {...zone(String(col.id))}
            className={`flex w-72 shrink-0 flex-col gap-2 rounded-lg border p-2 ${over === String(col.id) ? "border-brand bg-brand-subtle" : "border-line bg-surface"}`}
          >
            <header className="flex items-baseline justify-between px-1">
              <h2 className="font-semibold">{col.name}</h2>
              <span className="text-xs text-muted">
                {col.count} · {money(col.amount, currency)} · {Number(col.probability)} %
              </span>
            </header>
            {col.cards.length === 0 && <p className="px-1 py-4 text-center text-xs text-muted">Aucune affaire</p>}
            {col.cards.map((c) => (
              <article
                key={c.id}
                draggable={canMove}
                onDragStart={() => (dragged.current = c)}
                className={`card flex cursor-grab flex-col gap-1 p-2 text-sm ${c.stalled ? "border-warning" : ""}`}
              >
                <Link href={`/apps/crm/opportunities/${c.id}`} className="font-medium hover:underline">
                  {c.name}
                </Link>
                {c.account && <span className="text-muted">{c.account}</span>}
                <span className="font-semibold tabular-nums">{money(c.amount, c.currency)}</span>
                <span className="flex flex-wrap gap-x-2 text-xs text-muted">
                  {c.owner && <span>{c.owner}</span>}
                  {c.expected_close && <span>Clôture {new Date(c.expected_close).toLocaleDateString("fr-FR")}</span>}
                  {c.stalled && <span className="font-medium text-warning">Bloquée</span>}
                  {!c.next_activity_on && <span className="text-warning">Aucune activité prévue</span>}
                </span>
              </article>
            ))}
          </section>
        ))}
        {canClose && (
          <div className="flex w-40 shrink-0 flex-col gap-2">
            {(["win", "lose"] as const).map((k) => (
              <div
                key={k}
                {...zone(k)}
                className={`flex flex-1 items-center justify-center rounded-lg border-2 border-dashed p-4 text-center text-sm font-medium ${over === k ? "border-brand bg-brand-subtle" : k === "win" ? "border-success/50 text-success" : "border-danger/50 text-danger"}`}
              >
                {k === "win" ? "Gagné" : "Perdu"}
              </div>
            ))}
          </div>
        )}
      </div>
      {losing && (
        <form
          className="card flex max-w-xl flex-col gap-2 p-3"
          action={(f) =>
            start(async () => {
              const r = await closeCard(
                losing.id,
                "lose",
                String(f.get("reason") ?? ""),
                Number(f.get("lost_reason_id")) || undefined,
              );
              if (r.error) setError(r.error);
              setLosing(null);
            })
          }
        >
          <h2 className="font-semibold">Affaire perdue : {losing.name}</h2>
          <label className="flex flex-col gap-1 text-sm">
            Motif de perte
            <select name="lost_reason_id" required className="input">
              {reasons.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.name}
                </option>
              ))}
            </select>
          </label>
          <label className="flex flex-col gap-1 text-sm">
            Explication
            <textarea name="reason" required className="input" rows={2} />
          </label>
          <div className="flex gap-2">
            <button type="submit" className="btn-primary">
              Enregistrer la perte
            </button>
            <button type="button" className="btn-secondary" onClick={() => setLosing(null)}>
              Annuler
            </button>
          </div>
        </form>
      )}
    </div>
  );
}
