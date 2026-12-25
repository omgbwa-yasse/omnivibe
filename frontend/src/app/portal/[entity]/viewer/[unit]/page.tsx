import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";

import { ArchiveReader, type ReaderData } from "@/components/archive-reader";
import { API_URL } from "@/lib/api";

export const metadata: Metadata = { title: "Consultation des numérisations" };

/** Add-on historical_archives_viewer: the public reading of a unit's digitizations. */
export default async function PublicViewer({ params }: { params: Promise<{ entity: string; unit: string }> }) {
  const { entity, unit } = await params;
  if (!/^\d+$/.test(entity) || !/^\d+$/.test(unit)) notFound();
  const res = await fetch(`${API_URL}/historical_archives_viewer/public/${entity}/units/${unit}`, {
    cache: "no-store",
  });
  if (!res.ok) notFound();
  const data: ReaderData = await res.json();
  const base = `/portal/${entity}`;
  return (
    <div className="flex flex-col gap-3">
      <header>
        <Link href={`${base}/unit/${unit}`} className="text-sm text-muted underline">
          ← Retour à la notice
        </Link>
        <h1 className="text-xl font-semibold">
          {data.unit.reference_code} · {data.unit.title}
        </h1>
        <p className="text-sm text-muted">{[data.unit.level, data.unit.dates].filter(Boolean).join(" · ")}</p>
      </header>
      <ArchiveReader data={data} fileBase={`${base}/viewer/${unit}/file`} unitBase={`${base}/viewer`} />
    </div>
  );
}
