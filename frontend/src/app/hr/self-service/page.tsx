import type { Metadata } from "next";

import { AddonButton } from "@/components/addon-button";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { request } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

export const metadata: Metadata = { title: "Demandes des salariés" };

type Req = {
  id: number;
  employee: string;
  label: string;
  old_value: string;
  new_value: string;
  note: string;
  created_at: string;
};

/** Add-on hr_self_service: HR validates or refuses the changes asked by the employees. */
export default async function SelfServiceRequestsPage() {
  let data: { items: Req[]; pending: number };
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    data = await request("GET", `/hr_self_service/requests?entity=${entity.id}`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const page = "/hr/self-service";
  return (
    <>
      <ControlPanel crumbs={[{ label: "Dossiers RH", href: "/hr" }, { label: "Demandes des salariés" }]} />
      <div className="mx-auto flex w-full max-w-4xl flex-col gap-4 p-4">
        <h1 className="text-xl font-semibold">Demandes des salariés</h1>
        {data.items.length === 0 && <p className="text-muted">Aucune demande en attente.</p>}
        {data.items.map((r) => (
          <section key={r.id} className="card flex flex-col gap-2 p-4">
            <div className="flex flex-wrap items-baseline gap-2">
              <span className="font-medium">{r.employee}</span>
              <span className="text-sm text-muted">{r.label}</span>
              <span className="ml-auto text-xs text-muted">{new Date(r.created_at).toLocaleDateString("fr-FR")}</span>
            </div>
            <p className="text-sm">
              <span className="text-muted line-through">{r.old_value || "vide"}</span> → <strong>{r.new_value}</strong>
            </p>
            {r.note && <p className="text-xs text-muted">{r.note}</p>}
            <div className="flex flex-wrap gap-2">
              <AddonButton
                path={`/hr_self_service/requests/${r.id}/decide`}
                page={page}
                label="Valider"
                fields={{ decision: "approve" }}
                primary
              />
              <AddonButton
                path={`/hr_self_service/requests/${r.id}/decide`}
                page={page}
                label="Refuser"
                fields={{ decision: "reject" }}
              >
                <label className="sr-only" htmlFor={`why-${r.id}`}>
                  Motif du refus
                </label>
                <input id={`why-${r.id}`} name="reason" placeholder="Motif du refus" className="input w-48" />
              </AddonButton>
            </div>
          </section>
        ))}
      </div>
    </>
  );
}
