"use client";

import Link from "next/link";
import { useState, useTransition } from "react";

import { moveCard } from "./actions";

export type Card = { id: string; title: string; priority: string; due_on: string | null; overdue: boolean; assignee: string };
export type Column = { key: string; cards: Card[] };

const TITLES: Record<string, string> = { todo: "À faire", in_progress: "En cours", done: "Terminé" };
const PRIORITY: Record<string, string> = { urgent: "bg-red-500", high: "bg-orange-400", normal: "bg-sky-400", low: "bg-slate-300" };

export function KanbanBoard({ initial }: { initial: Column[] }) {
  const [cols, setCols] = useState(initial);
  const [drag, setDrag] = useState<string | null>(null);
  const [error, setError] = useState("");
  const [pending, start] = useTransition();

  function drop(to: string, index: number) {
    if (!drag) return;
    const from = cols.find((c) => c.cards.some((x) => x.id === drag));
    const card = from?.cards.find((x) => x.id === drag);
    if (!from || !card) return;
    const before = cols.map((c) => ({ ...c, cards: [...c.cards] }));
    const next = cols.map((c) => ({ ...c, cards: c.cards.filter((x) => x.id !== drag) }));
    const target = next.find((c) => c.key === to)!;
    const at = Math.min(index, target.cards.length);
    target.cards.splice(at, 0, card);
    setCols(next);
    setDrag(null);
    setError("");
    const prev = target.cards[at - 1]?.id;
    const nxt = target.cards[at + 1]?.id;
    start(async () => {
      const r = await moveCard(card.id, to, prev, nxt);
      if (!r.ok) {
        setCols(before);
        setError(r.message);
      }
    });
  }

  return (
    <div className="space-y-3">
      {error && (
        <p role="alert" className="rounded-md border border-red-300 bg-red-50 px-3 py-2 text-sm text-red-700">
          {error}
        </p>
      )}
      <div className="grid gap-3 md:grid-cols-3" aria-busy={pending}>
        {cols.map((col) => (
          <section
            key={col.key}
            aria-label={TITLES[col.key]}
            className="flex min-h-64 flex-col rounded-lg border border-line bg-surface-2 p-2"
            onDragOver={(e) => e.preventDefault()}
            onDrop={() => drop(col.key, col.cards.length)}
          >
            <h2 className="mb-2 flex items-center justify-between px-1 text-sm font-semibold">
              {TITLES[col.key]} <span className="text-muted">{col.cards.length}</span>
            </h2>
            <ul className="flex flex-1 flex-col gap-2">
              {col.cards.map((c, i) => (
                <li
                  key={c.id}
                  draggable
                  onDragStart={() => setDrag(c.id)}
                  onDragEnd={() => setDrag(null)}
                  onDragOver={(e) => e.preventDefault()}
                  onDrop={(e) => {
                    e.stopPropagation();
                    drop(col.key, i);
                  }}
                  className={`cursor-grab rounded-md border border-line bg-surface p-2 text-sm shadow-sm active:cursor-grabbing ${
                    drag === c.id ? "opacity-50" : ""
                  }`}
                >
                  <div className="flex items-start gap-2">
                    <span className={`mt-1.5 size-2 shrink-0 rounded-full ${PRIORITY[c.priority] ?? "bg-slate-300"}`} aria-hidden />
                    <Link href={`/tasks/${c.id}`} className="font-medium hover:underline">
                      {c.title}
                    </Link>
                  </div>
                  <div className="mt-1 flex justify-between text-xs text-muted">
                    <span>{c.assignee || "Non assignée"}</span>
                    {c.due_on && <span className={c.overdue ? "font-medium text-red-600" : ""}>{c.due_on.split("-").reverse().join("/")}</span>}
                  </div>
                </li>
              ))}
            </ul>
          </section>
        ))}
      </div>
    </div>
  );
}
