import type { Metadata } from "next";
import Link from "next/link";

import { AddonButton } from "@/components/addon-button";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { request } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";
import { formatDate } from "@/lib/labels";

export const metadata: Metadata = { title: "Entretiens en maintenance" };

type Job = {
  id: number;
  plate: string;
  vehicle_id: string;
  label: string;
  work_order: string;
  work_order_id: string;
  wo_status: string;
  state: string;
  error: string;
};
type Due = {
  id: string;
  plate: string;
  label: string;
  next_due_on: string | null;
  next_due_km: number | null;
  odometer: number;
};
const STATE: Record<string, string> = { open: "En cours", done: "Fait", cancelled: "Annulé" };

/** Add-on fleet_maintenance: due vehicle services become preventive work orders. */
export default async function FleetMaintenancePage() {
  let d: { jobs: Job[]; due: Due[]; can_order: boolean };
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    d = await request("GET", `/fleet_maintenance/jobs?entity=${entity.id}`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const page = "/fleet/maintenance";
  return (
    <>
      <ControlPanel crumbs={[{ label: "Flotte", href: "/fleet/vehicles" }, { label: "Entretiens en maintenance" }]} />
      <div className="mx-auto flex w-full max-w-3xl flex-col gap-4 p-4">
        <h1 className="text-xl font-semibold">Entretiens des véhicules</h1>
        <p className="text-sm text-muted">
          Un entretien arrivé à échéance devient un ordre de travail préventif. Sa validation enregistre
          l&apos;entretien et son coût dans la flotte.
        </p>
        {d.due.length > 0 && (
          <section className="card p-4">
            <h2 className="mb-2 font-semibold">À échéance, sans ordre de travail</h2>
            <ul className="flex flex-col gap-1 text-sm">
              {d.due.map((s) => (
                <li key={s.id} className="flex flex-wrap items-center gap-x-3">
                  <span className="w-28 font-medium">{s.plate}</span>
                  <span className="flex-1">
                    {s.label}
                    <span className="block text-xs text-muted">
                      {s.next_due_on && `le ${formatDate(s.next_due_on, "fr")}`}
                      {s.next_due_km &&
                        ` · à ${s.next_due_km.toLocaleString("fr-FR")} km (compteur ${s.odometer.toLocaleString("fr-FR")})`}
                    </span>
                  </span>
                  {d.can_order && (
                    <AddonButton
                      path={`/fleet_maintenance/services/${s.id}/order`}
                      page={page}
                      label="Créer l'ordre de travail"
                      ok="Ordre de travail créé."
                      primary
                    />
                  )}
                </li>
              ))}
            </ul>
          </section>
        )}
        {d.jobs.length === 0 && d.due.length === 0 && <p className="text-muted">Aucun entretien à échéance.</p>}
        <ul className="flex flex-col gap-1">
          {d.jobs.map((j) => (
            <li key={j.id} className="card flex flex-wrap items-baseline gap-x-3 p-3 text-sm">
              <Link href={`/fleet/vehicles/${j.vehicle_id}`} className="w-28 font-medium text-brand hover:underline">
                {j.plate}
              </Link>
              <span className="flex-1">{j.label}</span>
              <Link href={`/maintenance/work-orders/${j.work_order_id}`} className="text-brand hover:underline">
                {j.work_order}
              </Link>
              <span className="text-muted">{j.state === "open" ? j.wo_status : STATE[j.state]}</span>
              {j.error && <span className="w-full text-xs text-danger">{j.error}</span>}
            </li>
          ))}
        </ul>
      </div>
    </>
  );
}
