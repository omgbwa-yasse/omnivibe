import type { Metadata } from "next";
import Link from "next/link";

import { AddonButton } from "@/components/addon-button";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { request } from "@/lib/api";

export const metadata: Metadata = { title: "Maintenance de l'immobilisation" };

type Data = {
  linked: boolean;
  equipment?: { id: string; code: string; name: string; status: string; link: string };
  work_orders?: { id: string; number: string; title: string; status: string; link: string }[];
  work_orders_count?: number;
  maintenance_cost?: string;
};

/** Add-on fixed_assets_maintenance: the asset and its maintenance equipment are one thing. */
export default async function AssetMaintenancePage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  let d: Data;
  try {
    d = await request<Data>("GET", `/fixed_assets_maintenance/assets/${id}`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const page = `/fixed-assets/${id}/maintenance`;
  const cost = Number(d.maintenance_cost ?? 0).toLocaleString("fr-FR");
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: "Immobilisations", href: "/fixed-assets" },
          { label: "Fiche", href: `/fixed-assets/${id}` },
          { label: "Maintenance" },
        ]}
      />
      <div className="mx-auto flex w-full max-w-3xl flex-col gap-4 p-4">
        <h1 className="text-xl font-semibold">Maintenance</h1>
        {!d.linked || !d.equipment ? (
          <section className="card flex flex-col gap-3 p-4">
            <p className="text-sm text-muted">
              Cette immobilisation n&apos;est pas encore suivie en maintenance. Créez son équipement : il reprend son
              nom et son numéro de série ; sa cession ou sa mise au rebut le retire du parc.
            </p>
            <AddonButton
              path={`/fixed_assets_maintenance/assets/${id}`}
              page={page}
              label="Créer l'équipement"
              ok="Équipement créé."
              primary
            />
          </section>
        ) : (
          <>
            <section className="card grid grid-cols-3 gap-3 p-4 text-sm">
              <div>
                <p className="text-muted">Équipement</p>
                <Link href={d.equipment.link} className="font-medium text-brand hover:underline">
                  {d.equipment.code} {d.equipment.name}
                </Link>
              </div>
              <div>
                <p className="text-muted">Ordres de travail</p>
                <p className="text-lg font-semibold">{d.work_orders_count}</p>
              </div>
              <div>
                <p className="text-muted">Coût de maintenance</p>
                <p className="text-lg font-semibold">{cost}</p>
              </div>
            </section>
            <ul className="flex flex-col gap-1">
              {(d.work_orders ?? []).map((o) => (
                <li key={o.id} className="card flex gap-3 p-3 text-sm">
                  <Link href={o.link} className="flex-1 text-brand hover:underline">
                    {o.number} {o.title}
                  </Link>
                  <span className="text-muted">{o.status}</span>
                </li>
              ))}
            </ul>
          </>
        )}
      </div>
    </>
  );
}
