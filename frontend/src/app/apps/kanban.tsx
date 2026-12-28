"use client";

import Link from "next/link";
import { useActionState, useRef, useState } from "react";

import { FormAlert, type FormState } from "@/components/form";
import type { AppsText } from "@/lib/apps-text";

import { runAction } from "./actions";

export type KanbanCard = { id: string; label: string; status: string; lines: string[] };
export type KanbanMove = { name: string; label: string; sources: string[]; target: string };

/**  's kanban: one column per state; a card moved to a column runs the workflow operation leading there. */
export function KanbanBoard({
  columns,
  cards,
  moves,
  endpoint,
  base,
  canMove,
  text,
}: {
  columns: { value: string; label: string }[];
  cards: KanbanCard[];
  moves: KanbanMove[];
  endpoint: string;
  base: string;
  canMove: boolean;
  text: AppsText;
}) {
  const [state, run, pending] = useActionState<FormState, FormData>(runAction, {});
  const [over, setOver] = useState<string | null>(null);
  const [refused, setRefused] = useState(false);
  const [dragging, setDragging] = useState<KanbanCard | null>(null);
  const dragged = useRef<KanbanCard | null>(null);
  const moveFor = (c: KanbanCard, target: string) =>
    moves.find((m) => m.target === target && m.sources.includes(c.status));

  const go = (c: KanbanCard, target: string) => {
    if (c.status === target) return;
    const m = moveFor(c, target);
    setRefused(!m);
    if (!m) return;
    const f = new FormData();
    f.set("__endpoint", endpoint);
    f.set("__id", c.id);
    f.set("__action", m.name);
    f.set("__page", base);
    f.set("__meta", "[]");
    run(f);
  };

  return (
    <div className="flex flex-col gap-2">
      {refused && <FormAlert state={{ error: text.moveRefused }} />}
      <FormAlert state={state} />
      <div className="flex snap-x snap-mandatory gap-3 overflow-x-auto pb-2 sm:snap-none" aria-busy={pending}>
        {columns.map((col) => {
          const mine = cards.filter((c) => c.status === col.value);
          return (
            <section
              key={col.value}
              aria-labelledby={`col-${col.value}`}
              className={`flex w-[85vw] shrink-0 snap-start flex-col sm:w-64 gap-2 rounded-lg bg-gray-50 p-2 transition-opacity dark:bg-gray-900 ${over === col.value ? "ring-2 ring-brand" : ""} ${dragging && dragging.status !== col.value && !moveFor(dragging, col.value) ? "opacity-50" : ""}`}
              onDragOver={(e) => {
                if (!canMove || !dragged.current) return;
                e.preventDefault();
                setOver(col.value);
              }}
              onDragLeave={() => setOver(null)}
              onDrop={(e) => {
                e.preventDefault();
                setOver(null);
                setDragging(null);
                if (dragged.current) go(dragged.current, col.value);
                dragged.current = null;
              }}
            >
              <h3 id={`col-${col.value}`} className="flex items-center justify-between px-1 text-sm font-semibold">
                {col.label} <span className="font-normal text-muted">{mine.length}</span>
              </h3>
              <ul className="flex flex-col gap-2">
                {mine.map((c) => {
                  const targets = columns.filter((x) => x.value !== c.status && moveFor(c, x.value));
                  return (
                    <li
                      key={c.id}
                      draggable={canMove && targets.length > 0 && !pending}
                      onDragStart={(e) => {
                        dragged.current = c;
                        setDragging(c);
                        e.dataTransfer.effectAllowed = "move";
                      }}
                      onDragEnd={() => {
                        setDragging(null);
                        setOver(null);
                      }}
                      // Keyboard: Alt + ← / → moves the card to the previous / next column it may go to.
                      tabIndex={canMove && targets.length > 0 ? 0 : undefined}
                      aria-keyshortcuts={canMove && targets.length > 0 ? "Alt+ArrowLeft Alt+ArrowRight" : undefined}
                      onKeyDown={(e) => {
                        if (!e.altKey || (e.key !== "ArrowLeft" && e.key !== "ArrowRight")) return;
                        e.preventDefault();
                        const i = columns.findIndex((x) => x.value === c.status);
                        const side = e.key === "ArrowRight" ? columns.slice(i + 1) : columns.slice(0, i).reverse();
                        const next = side.find((x) => moveFor(c, x.value));
                        if (next) go(c, next.value);
                      }}
                      className={`card flex flex-col gap-1 p-3 text-sm ${canMove && targets.length > 0 ? "cursor-grab active:cursor-grabbing" : ""} ${dragging?.id === c.id ? "opacity-50" : ""}`}
                    >
                      <Link href={`${base}/${c.id}`} className="font-medium text-brand hover:underline">
                        {c.label}
                      </Link>
                      {c.lines.map((l, i) => (
                        <span key={i} className="truncate text-xs text-muted">
                          {l}
                        </span>
                      ))}
                    </li>
                  );
                })}
              </ul>
            </section>
          );
        })}
      </div>
    </div>
  );
}
