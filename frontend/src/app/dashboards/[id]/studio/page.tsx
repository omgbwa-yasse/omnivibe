import type { Metadata } from "next";

import { AddonLink } from "@/components/addon-link";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { request } from "@/lib/api";

import type { Cell } from "./actions";
import { StudioGrid } from "./grid";

export const metadata: Metadata = { title: "Studio de tableau de bord" };

/** Add-on dashboards_studio: free grid layout of a dashboard. */
export default async function StudioPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  let layout: Cell[];
  let name = "";
  try {
    layout = (await request<{ layout: Cell[] }>("GET", `/dashboards_studio/boards/${encodeURIComponent(id)}/layout`)).layout;
    name = (await request<{ name: string }>("GET", `/dashboards/boards/${encodeURIComponent(id)}`).catch(() => ({ name: "" }))).name;
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: "Tableaux de bord", href: "/dashboards?list=1" },
          { label: name || "Tableau", href: `/dashboards/${id}` },
          { label: "Studio" },
        ]}
      >
        <AddonLink addon="dashboards_studio" href="/apps/dashboards_studio" label="Indicateurs personnalisés" />
      </ControlPanel>
      <div className="p-4">
        <StudioGrid boardId={id} initial={layout} labels={{}} />
      </div>
    </>
  );
}
