import type { Metadata } from "next";
import Link from "next/link";

import { ApiErrorState, ControlPanel, EmptyState } from "@/components/ui";
import { request } from "@/lib/api";

export const metadata: Metadata = { title: "Cartes" };

/** Add-on studio_maps: the map views of the entity. */
export default async function MapsPage() {
  let rows: { id: number; name: string; is_active: boolean }[];
  try {
    rows = (await request<{ data: { id: number; name: string; is_active: boolean }[] }>("GET", "/studio_maps/map-views?limit=200")).data;
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  return (
    <>
      <ControlPanel crumbs={[{ label: "Studio", href: "/studio" }, { label: "Cartes" }]}>
        <Link href="/apps/studio_maps" className="btn-secondary">
          Gérer les cartes
        </Link>
      </ControlPanel>
      <div className="p-4">
        {rows.length ? (
          <ul className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
            {rows
              .filter((r) => r.is_active)
              .map((r) => (
                <li key={r.id}>
                  <Link href={`/studio/maps/${r.id}`} className="block rounded-lg border border-line p-3 hover:border-brand">
                    {r.name}
                  </Link>
                </li>
              ))}
          </ul>
        ) : (
          <EmptyState title="Aucune carte" />
        )}
      </div>
    </>
  );
}
