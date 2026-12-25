import Link from "next/link";
import { FileText } from "lucide-react";

import type { Card } from "@/lib/portal";

export function UnitCard({ entity, card }: { entity: string; card: Card }) {
  return (
    <li className="card p-4">
      <Link href={`/portal/${entity}/unit/${card.id}`} className="font-medium text-brand hover:underline">
        {card.title}
      </Link>
      <p className="text-xs text-muted">
        {card.reference_code} · {card.level}
        {card.dates ? ` · ${card.dates}` : ""}
        {card.creator ? ` · ${card.creator}` : ""}
        {card.has_files && <FileText className="ms-1 inline size-3" aria-label="fichiers numériques" />}
      </p>
      {(card.caption || card.summary) && <p className="mt-1 text-sm">{card.caption || card.summary}</p>}
    </li>
  );
}
