"use client";

import { useState, useTransition, type ReactNode } from "react";
import { ArrowLeft, ArrowRight, GripVertical } from "lucide-react";

import { useT } from "@/i18n/client";

import { reorderWidgets } from "../actions";

type Item = { id: string; label: string; span: string; node: ReactNode };

/** F04 — widgets reordered by drag and drop (mouse) or with the arrow buttons (keyboard, touch). */
export function SortableGrid({ boardId, items, editable }: { boardId: string; items: Item[]; editable: boolean }) {
  const { t } = useT();
  const [order, setOrder] = useState(items.map((i) => i.id));
  const [dragged, setDragged] = useState<string | null>(null);
  const [over, setOver] = useState<string | null>(null);
  const [pending, start] = useTransition();
  const byId = new Map(items.map((i) => [i.id, i]));
  const ids = order.filter((id) => byId.has(id)).concat(items.map((i) => i.id).filter((id) => !order.includes(id)));

  const save = (next: string[]) => {
    setOrder(next);
    start(async () => {
      await reorderWidgets(boardId, next);
    });
  };
  const move = (id: string, to: number) => {
    const next = ids.filter((x) => x !== id);
    next.splice(Math.max(0, Math.min(to, next.length)), 0, id);
    save(next);
  };

  return (
    <div className="grid gap-3 md:grid-cols-4" aria-busy={pending}>
      {ids.map((id, index) => {
        const item = byId.get(id)!;
        return (
          <div
            key={id}
            className={`relative ${item.span} ${over === id && dragged !== id ? "rounded-lg ring-2 ring-brand" : ""} ${
              dragged === id ? "opacity-50" : ""
            }`}
            draggable={editable}
            onDragStart={(e) => {
              setDragged(id);
              e.dataTransfer.effectAllowed = "move";
            }}
            onDragOver={(e) => {
              if (!dragged) return;
              e.preventDefault();
              setOver(id);
            }}
            onDragLeave={() => setOver((o) => (o === id ? null : o))}
            onDrop={(e) => {
              e.preventDefault();
              if (dragged && dragged !== id) move(dragged, ids.indexOf(id));
              setDragged(null);
              setOver(null);
            }}
            onDragEnd={() => {
              setDragged(null);
              setOver(null);
            }}
          >
            {item.node}
            {editable && (
              <div className="absolute end-10 top-3 flex items-center gap-1 text-muted">
                <GripVertical className="size-4 cursor-grab" aria-hidden />
                <button
                  type="button"
                  className="rounded p-1 hover:bg-gray-100 disabled:opacity-30 dark:hover:bg-gray-800"
                  disabled={index === 0 || pending}
                  onClick={() => move(id, index - 1)}
                  aria-label={t("dashboards.moveBefore", { name: item.label })}
                >
                  <ArrowLeft className="size-4" aria-hidden />
                </button>
                <button
                  type="button"
                  className="rounded p-1 hover:bg-gray-100 disabled:opacity-30 dark:hover:bg-gray-800"
                  disabled={index === ids.length - 1 || pending}
                  onClick={() => move(id, index + 1)}
                  aria-label={t("dashboards.moveAfter", { name: item.label })}
                >
                  <ArrowRight className="size-4" aria-hidden />
                </button>
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}
