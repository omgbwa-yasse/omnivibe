"use client";

import { Minus, Plus } from "lucide-react";
import { useState, useTransition } from "react";

import { saveLayout, type Cell } from "./actions";

const COLS = 12;

/** Add-on dashboards_studio: the widgets on a free 12-column grid (drag onto a cell, resize with the buttons). */
export function StudioGrid({ boardId, initial, labels }: { boardId: string; initial: Cell[]; labels: Record<string, string> }) {
  const [cells, setCells] = useState(initial);
  const [dragged, setDragged] = useState<string | null>(null);
  const [message, setMessage] = useState("");
  const [pending, start] = useTransition();
  const rows = Math.max(6, ...cells.map((c) => c.y + c.h + 1));

  const change = (id: string, patch: Partial<Cell>) =>
    setCells((cur) =>
      cur.map((c) => {
        if (c.widget !== id) return c;
        const n = { ...c, ...patch };
        n.w = Math.max(1, Math.min(COLS, n.w));
        n.h = Math.max(1, Math.min(8, n.h));
        n.x = Math.max(0, Math.min(COLS - n.w, n.x));
        n.y = Math.max(0, n.y);
        return n;
      }),
    );

  const save = () =>
    start(async () => {
      try {
        const r = await saveLayout(boardId, cells);
        setCells(r.layout);
        setMessage("Grille enregistrée");
      } catch {
        setMessage("La grille n'a pas pu être enregistrée");
      }
    });

  return (
    <div className="flex flex-col gap-3">
      <div className="flex items-center gap-2">
        <button type="button" className="btn-primary" disabled={pending} onClick={save}>
          Enregistrer la grille
        </button>
        <span className="text-sm text-muted" role="status">
          {message}
        </span>
      </div>
      <div
        className="relative grid gap-2 rounded-lg border border-dashed border-gray-300 p-2 dark:border-gray-700"
        style={{ gridTemplateColumns: `repeat(${COLS}, minmax(0, 1fr))`, gridAutoRows: "4.5rem" }}
      >
        {Array.from({ length: rows * COLS }, (_, i) => (
          <div
            key={`cell-${i}`}
            className="rounded bg-gray-50 dark:bg-gray-900"
            style={{ gridColumn: (i % COLS) + 1, gridRow: Math.floor(i / COLS) + 1 }}
            onDragOver={(e) => dragged && e.preventDefault()}
            onDrop={(e) => {
              e.preventDefault();
              if (dragged) change(dragged, { x: i % COLS, y: Math.floor(i / COLS) });
              setDragged(null);
            }}
          />
        ))}
        {cells.map((c) => (
          <div
            key={c.widget}
            draggable
            onDragStart={() => setDragged(c.widget)}
            onDragEnd={() => setDragged(null)}
            className="z-10 flex cursor-grab flex-col justify-between rounded-lg border border-brand bg-surface p-2 text-sm shadow-sm"
            style={{ gridColumn: `${c.x + 1} / span ${c.w}`, gridRow: `${c.y + 1} / span ${c.h}` }}
          >
            <span className="font-medium">{c.title || labels[c.indicator] || c.indicator}</span>
            <span className="flex flex-wrap items-center gap-1 text-xs text-muted">
              Largeur
              <button type="button" className="rounded p-0.5 hover:bg-gray-100" aria-label="Moins large" onClick={() => change(c.widget, { w: c.w - 1 })}>
                <Minus className="size-3" aria-hidden />
              </button>
              {c.w}
              <button type="button" className="rounded p-0.5 hover:bg-gray-100" aria-label="Plus large" onClick={() => change(c.widget, { w: c.w + 1 })}>
                <Plus className="size-3" aria-hidden />
              </button>
              Hauteur
              <button type="button" className="rounded p-0.5 hover:bg-gray-100" aria-label="Moins haut" onClick={() => change(c.widget, { h: c.h - 1 })}>
                <Minus className="size-3" aria-hidden />
              </button>
              {c.h}
              <button type="button" className="rounded p-0.5 hover:bg-gray-100" aria-label="Plus haut" onClick={() => change(c.widget, { h: c.h + 1 })}>
                <Plus className="size-3" aria-hidden />
              </button>
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}
