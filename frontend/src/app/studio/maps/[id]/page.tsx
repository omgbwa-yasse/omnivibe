import type { Metadata } from "next";

import { ApiErrorState, ControlPanel } from "@/components/ui";
import { request } from "@/lib/api";

import { StudioMap, type Point } from "./map";

export const metadata: Metadata = { title: "Carte" };

type Data = { name: string; points: Point[]; missing: number; legend: { label: string; color: string }[] };

/** Add-on studio_maps: a map view of a Studio object. */
export default async function MapPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  let data: Data;
  try {
    data = await request<Data>("GET", `/studio_maps/views/${encodeURIComponent(id)}/points`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  return (
    <>
      <ControlPanel
        crumbs={[{ label: "Studio", href: "/studio" }, { label: "Cartes", href: "/apps/studio_maps" }, { label: data.name }]}
      />
      <div className="flex flex-col gap-3 p-4">
        <div className="flex flex-wrap items-center gap-3 text-sm">
          <span>{data.points.length} sur la carte</span>
          {data.missing > 0 && <span className="text-muted">{data.missing} sans position</span>}
          {data.legend.map((l) => (
            <span key={l.label} className="flex items-center gap-1">
              <span className="inline-block size-3 rounded-full" style={{ background: l.color }} aria-hidden />
              {l.label}
            </span>
          ))}
        </div>
        <StudioMap points={data.points} />
      </div>
    </>
  );
}
