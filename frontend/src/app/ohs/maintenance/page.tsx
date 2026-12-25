import type { Metadata } from "next";

import { AddonButton } from "@/components/addon-button";
import { Select } from "@/components/form";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { request } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

export const metadata: Metadata = { title: "Dangers et maintenance" };

type Row = {
  id: string;
  activity: string;
  description: string;
  site: string;
  category: string;
  status: string;
  equipment: { id: string; name: string; code: string } | null;
  work_orders: number;
};

/** Add-on ohs_maintenance: a hazard on an equipment becomes a maintenance work order. */
export default async function OhsMaintenancePage() {
  let d: { data: Row[]; equipment: { id: string; label: string }[] };
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    d = await request("GET", `/ohs_maintenance/hazards?entity=${entity.id}`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const page = "/ohs/maintenance";
  return (
    <>
      <ControlPanel crumbs={[{ label: "Santé et sécurité", href: "/ohs" }, { label: "Dangers et maintenance" }]} />
      <div className="mx-auto flex w-full max-w-4xl flex-col gap-4 p-4">
        <h1 className="text-xl font-semibold">Dangers liés aux équipements</h1>
        <p className="text-sm text-muted">
          Reliez un danger du document unique à l&apos;équipement en cause et demandez sa remise en état à la
          maintenance. Un incident sur ce danger crée un ordre de travail urgent.
        </p>
        {d.data.length === 0 && <p className="text-muted">Aucun danger évalué.</p>}
        <ul className="flex flex-col gap-2">
          {d.data.map((h) => (
            <li key={h.id} className="card flex flex-col gap-2 p-3 text-sm">
              <div className="flex flex-wrap items-baseline gap-x-3">
                <span className="flex-1 font-medium">{h.activity}</span>
                <span className="text-muted">
                  {h.site} · {h.category}
                </span>
                {h.work_orders > 0 && <span className="text-success">{h.work_orders} ordre(s) de travail</span>}
              </div>
              <p className="text-muted">{h.description}</p>
              <AddonButton
                path={`/ohs_maintenance/hazards/${h.id}/work-order`}
                page={page}
                label="Demander une intervention"
                ok="Ordre de travail créé."
              >
                <Select
                  name="equipment_id"
                  label="Équipement"
                  defaultValue={h.equipment?.id ?? ""}
                  placeholder={h.equipment ? `Même équipement (${h.equipment.code})` : "Choisir l'équipement…"}
                  options={d.equipment.map((e) => ({ value: e.id, label: e.label }))}
                />
              </AddonButton>
            </li>
          ))}
        </ul>
      </div>
    </>
  );
}
